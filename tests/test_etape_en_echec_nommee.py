"""Une étape refusée par Terraform fait ÉCHOUER les tests, elle ne les bloque pas.

Le défaut corrigé
-----------------

Une fixture qui appelle `pytest.fail` quand `terraform init`, `plan` ou `apply`
échoue sort dans la phase *setup*. pytest la compte comme une ERREUR, et
dsoxlab affiche alors tous les critères du lab « non évalués ». L'apprenant dont
la configuration a une faute voit un lab bloqué, pas un échec qui nomme
l'étape. Le rapport d'adoption du 2026-12-01 l'a relevé sur 78 labs.

Le patron qui le corrige vit dans `conftest.py` (`EtapeEnEchec`) : la fixture
RENVOIE l'échec, et le hook `pytest_pyfunc_call` le transforme en échec du
test, avec son message.

Ce que ce fichier tient
-----------------------

1. Aucune fixture d'un lab n'appelle `pytest.fail` ni ne contient d'`assert`,
   directement ou par une fonction du même fichier : un assert qui échoue dans
   une fixture est la même erreur de préparation (élargi le 2026-12-01, quand
   il a révélé 16 labs que le seul `pytest.fail` laissait passer). Une fonction
   auxiliaire lève `EtapeEnEchec`, la fixture qui l'appelle la rattrape et la
   renvoie. Les labs pas encore repris sont listés dans
   `RESTANTS` : la liste ne peut que rétrécir. Un lab qui en sort sans être
   repris, ou un lab repris qui y reste, fait échouer le test.
2. Chaque lab repris, joué contre un faux `terraform` qui refuse tout, ne sort
   AUCUNE erreur : ses tests échouent. La CI n'a pas Terraform, d'où le faux.
"""

from __future__ import annotations

import ast
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
LABS = REPO / "labs"

#: Labs dont une fixture lève encore `pytest.fail` ou contient un `assert`, par chemin sous labs/
#: À reprendre par lots ; un lab repris se retire d'ici.
RESTANTS = frozenset({
    "aws/backend-s3-remote-state",
    "aws/iam-role-policy-instance-profile",
    "aws/import-moved-drift",
    "aws/launch-template-autoscaling",
    "aws/provider-aws-first-ec2",
    "aws/sg-subnet-instance",
    "certifications/associate/mock-004",
    "certifications/professional/capstone1-resource-lifecycle",
    "certifications/professional/capstone2-dynamic-config",
    "certifications/professional/capstone4-modules",
    "certifications/professional/capstone5-providers",
    "certifications/professional/capstone6-hcp",
    "certifications/professional/mock-pro",
    "first-infra/ansible",
    "first-infra/debug-apply",
    "first-infra/first-infrastructure",
    "first-infra/variables-outputs",
    "first-infra/virtual-network",
    "first-infra/vm-libvirt",
})

#: Labs repris dont les tests se jouent sans service extérieur : le faux
#: terraform suffit à prouver qu'un refus ne produit aucune erreur.
REPRIS = (
    "environments/monorepo-vs-repo-per-stack",
    "environments/organize-terraform-repo",
    "environments/per-environment-variables",
    "environments/separate-environments",
    "environments/terraform-in-automation",
    "environments/when-to-use-workspaces",
    "environments/workspace",
    "getting-started/cli-terraform",
    "getting-started/declarative-vs-imperative",
    "getting-started/install-terraform",
    "getting-started/providers-resources-data-sources",
    "getting-started/terraform-overview",
    "getting-started/terraform-project-structure",
    "getting-started/terraform-vs-opentofu",
    "hcp-terraform/hcp-terraform-overview",
    "hcp-terraform/hcp-workspaces",
    "hcp-terraform/policy-as-code",
    # hcp-terraform/premier-run-distant n'est pas ici : sans jeton HCP
    # Terraform, il saute tous ses tests, et la CI n'en a pas. Le contrôle
    # statique le couvre. Banc réel avec jeton : 0 erreur (2026-12-01).
    "hcp-terraform/projects-teams",
    "hcp-terraform/remote-runs",
    "hcp-terraform/shared-credentials",
    "hcp-terraform/variable-sets",
    "modules/create-modules",
    "modules/module-anti-patterns",
    "modules/module-best-practices",
    "modules/module-local",
    "modules/module-registry",
    "modules/module-structure",
    "modules/module-variables-outputs",
    "modules/test-module",
    "state/backup-restore-state",
    "state/diagnose-state",
    "state/removed-block",
    "state/state-locking",
    "state/terraform-state-list",
    "state/terraform-state-mv",
    "state/terraform-state-rm",
    "state/terraform-state-show",
    "state/understand-state",
    "write-code/conditionals",
    "write-code/count",
    "write-code/data-sources",
    "write-code/declare-resources",
    "write-code/depends-on",
    "write-code/dynamic-blocks",
    "write-code/expressions",
    "write-code/for-each",
    "write-code/for-loops",
    "write-code/functions",
    "write-code/lifecycle",
    "write-code/locals",
    "write-code/outputs",
    "write-code/provider-defined-functions",
    "write-code/providers",
    "write-code/sensitive-data/ephemeral-values",
    "write-code/sensitive-data/sensitive-values",
    "write-code/sensitive-data/vault-secrets",
    "write-code/sensitive-data/write-only-arguments",
    "write-code/style-guide",
    "write-code/tfvars-files",
    "write-code/validation-check-preconditions",
    "write-code/variables",
    "write-code/version-constraints",
)


def _est_fixture(fonction: ast.FunctionDef) -> bool:
    for decorateur in fonction.decorator_list:
        cible = decorateur.func if isinstance(decorateur, ast.Call) else decorateur
        if isinstance(cible, ast.Attribute) and cible.attr == "fixture":
            return True
        if isinstance(cible, ast.Name) and cible.id == "fixture":
            return True
    return False


def _appelle_fail(noeud: ast.AST) -> bool:
    return any(
        isinstance(x, ast.Call)
        and isinstance(x.func, ast.Attribute)
        and x.func.attr == "fail"
        and isinstance(x.func.value, ast.Name)
        and x.func.value.id == "pytest"
        for x in ast.walk(noeud)
    )


def _asserte(noeud: ast.AST) -> bool:
    """Un `assert` qui échoue dans une fixture est, lui aussi, une ERREUR de
    préparation : dsoxlab l'affiche « non évaluée », comme un pytest.fail."""
    return any(isinstance(x, ast.Assert) for x in ast.walk(noeud))


def _fixtures_qui_bloquent(fichier: Path) -> list[str]:
    """Fixtures qui appellent pytest.fail ou contiennent un assert, en suivant
    les fonctions du fichier qu'elles appellent."""
    arbre = ast.parse(fichier.read_text(encoding="utf-8"))
    fonctions = {n.name: n for n in arbre.body if isinstance(n, ast.FunctionDef)}

    def bloque(fonction: ast.FunctionDef, vues: set[str]) -> bool:
        if _appelle_fail(fonction) or _asserte(fonction):
            return True
        for x in ast.walk(fonction):
            if (isinstance(x, ast.Call) and isinstance(x.func, ast.Name)
                    and x.func.id in fonctions and x.func.id not in vues):
                vues.add(x.func.id)
                if bloque(fonctions[x.func.id], vues):
                    return True
        return False

    return sorted(n.name for n in fonctions.values() if _est_fixture(n) and bloque(n, set()))


def _lab_de(fichier: Path) -> str:
    """`labs/<…>/challenge/tests/test_x.py` → `<…>`."""
    return str(fichier.relative_to(LABS).parent.parent.parent)


def _labs_qui_bloquent() -> dict[str, list[str]]:
    trouves: dict[str, list[str]] = {}
    for fichier in sorted(LABS.rglob("challenge/tests/test_*.py")):
        fautives = _fixtures_qui_bloquent(fichier)
        if fautives:
            trouves.setdefault(_lab_de(fichier), []).extend(fautives)
    return trouves


def test_aucune_fixture_nouvelle_ne_bloque_le_lab() -> None:
    bloquants = _labs_qui_bloquent()
    nouveaux = {lab: f for lab, f in bloquants.items() if lab not in RESTANTS}
    assert not nouveaux, (
        "Ces fixtures appellent pytest.fail ou contiennent un assert : un refus y devient une "
        "ERREUR, que dsoxlab affiche « non évaluée ». Renvoyer un EtapeEnEchec "
        f"(voir conftest.py) :\n{nouveaux}"
    )


def test_la_liste_des_restants_ne_garde_que_des_labs_a_reprendre() -> None:
    bloquants = _labs_qui_bloquent()
    repris = sorted(RESTANTS - set(bloquants))
    assert not repris, (
        "Ces labs ne bloquent plus : les retirer de RESTANTS, pour que la liste "
        f"dise vrai et qu'une rechute se voie :\n{repris}"
    )


FAUX_TERRAFORM = """#!/usr/bin/env python3
import sys
sys.exit("Error: refus simulé de terraform " + " ".join(sys.argv[1:2]))
"""


@pytest.mark.parametrize("lab", REPRIS)
def test_un_refus_de_terraform_fait_echouer_sans_bloquer(tmp_path: Path, lab: str) -> None:
    assert lab not in RESTANTS
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    faux = bin_dir / "terraform"
    faux.write_text(FAUX_TERRAFORM, encoding="utf-8")
    faux.chmod(0o755)

    work = tmp_path / "work"
    fixtures = LABS / lab / "fixtures"
    if fixtures.is_dir():
        shutil.copytree(fixtures, work)
    else:
        work.mkdir()

    env = dict(
        os.environ,
        PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        LAB_WORKDIR=str(work),
        LAB_NO_REPLAY="1",
        DSOXLAB_LANG="fr",
    )
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(LABS / lab / "challenge" / "tests"),
         "-q", "--no-header", "-rA", "-p", "no:cacheprovider"],
        cwd=REPO, env=env, capture_output=True, text=True, check=False,
    )
    sortie = proc.stdout + proc.stderr
    erreurs = [ligne for ligne in sortie.splitlines() if ligne.startswith("ERROR ")]
    assert not erreurs, (
        f"{lab} : un refus de terraform sort en ERREUR, que dsoxlab affiche "
        "« non évaluée ».\n" + "\n".join(erreurs) + f"\n{sortie[-1500:]}"
    )
    assert "FAILED " in sortie, (
        f"{lab} : aucun test n'a échoué alors que terraform refuse tout : "
        f"le banc ne mesure rien.\n{sortie[-1500:]}"
    )
    # dsoxlab lit le message d'un lab ordinaire sur la ligne `E   Failed: …`.
    assert re.search(r"^E\s{2,}Failed: ", sortie, re.MULTILINE), (
        f"{lab} : le message de l'étape refusée n'apparaît pas sur une ligne "
        "`E   Failed:`, et dsoxlab affichera le critère sans sa cause.\n"
        f"{sortie[-1500:]}"
    )
