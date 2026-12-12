"""Tests fonctionnels du lab « acheminer un plan relu jusqu'à un apply autorisé ».

La préparation fait de `depot/` un dépôt Git : deux racines, `recette` et
`production`, appliquées en version 1.4.0 ; sur `main`, la version 1.5.0 attend
d'être livrée ; la branche `contribution` porte un essai non relu. Deux étapes,
`chaine/preparer` et `chaine/appliquer`, forment la chaîne que l'apprenant rend
sûre. Une fausse valeur sensible, dite comme telle, est rangée hors du dépôt,
dans `secrets/`.

Aucun test ne lit les scripts de l'apprenant : chaque test les EXÉCUTE, dans
une copie du dossier de travail qui repart des states de départ, et mesure ce
qui a été appliqué. Le vrai dossier de l'apprenant n'est jamais modifié.

Versions mesurées : Terraform 1.17.3, hashicorp/local 2.9.1.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from conftest import (
    EtapeEnEchec,
    exiger_workdir,
    message,
    workdir_lab,
)

pytestmark = pytest.mark.no_replay

WORKDIR = workdir_lab(__file__)
LAB_ID = "environments-reviewed-plan-handoff"
DUREE_MAX = 300
GIT = ["git", "-c", "user.name=correcteur", "-c", "user.email=correcteur@example.invalid",
       "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]


# ── Ce que la préparation a retenu ───────────────────────────────────────────

@pytest.fixture(scope="module")
def terrain() -> dict | EtapeEnEchec:
    exiger_workdir(WORKDIR, LAB_ID)
    etat = os.environ.get("LAB_STATE_DIR")
    if not etat:
        return EtapeEnEchec(message(
            en="LAB_STATE_DIR missing: start the lab with `dsoxlab run`, then "
            "grade it with `dsoxlab check`.",
            fr="LAB_STATE_DIR absent : lancez le lab par `dsoxlab run`, puis "
            "notez-le par `dsoxlab check`.",
        ))
    fichier = Path(etat) / "lab.json"
    if not fichier.is_file():
        return EtapeEnEchec(message(
            en=f"{fichier} missing: the preparation did not run (`dsoxlab run`).",
            fr=f"{fichier} absent : la préparation n'a pas tourné (`dsoxlab run`).",
        ))
    donnees = json.loads(fichier.read_text())
    donnees["origine"] = Path(etat) / "origine"
    return donnees


# ── La copie de travail du correcteur ────────────────────────────────────────

class Copie:
    """Une copie du dossier de travail, repartie des states de départ."""

    def __init__(self, terrain: dict, racine: Path) -> None:
        self.racine = racine
        shutil.copytree(WORKDIR, racine, symlinks=True)
        self.depot = racine / "depot"
        # Les étapes telles que l'apprenant les a écrites, quelle que soit la
        # branche sur laquelle la copie se trouvera.
        self._chaine = {f.name: f.read_bytes() for f in (WORKDIR / "depot" / "chaine").iterdir()
                        if f.is_file()}
        self.git("switch", "-q", "-f", "main")
        self.remettre_la_chaine()
        for nom in ("artefacts", "journaux"):
            shutil.rmtree(self.depot / nom, ignore_errors=True)
        for env in ("recette", "production"):
            dossier = self.depot / "envs" / env
            (dossier / "terraform.tfstate.backup").unlink(missing_ok=True)
            (dossier / ".terraform.tfstate.lock.info").unlink(missing_ok=True)
            shutil.copy2(terrain["origine"] / env / "terraform.tfstate",
                         dossier / "terraform.tfstate")
            deploye = racine / "deploiement" / env
            deploye.mkdir(parents=True, exist_ok=True)
            shutil.copy2(terrain["origine"] / env / "service.conf", deploye / "service.conf")

    def remettre_la_chaine(self) -> None:
        dossier = self.depot / "chaine"
        dossier.mkdir(exist_ok=True)
        for nom, contenu in self._chaine.items():
            (dossier / nom).write_bytes(contenu)

    def git(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run([*GIT, *args], cwd=self.depot, capture_output=True,
                              text=True, check=False, timeout=DUREE_MAX)

    def etape(self, nom: str, env: str,
              variables: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", f"chaine/{nom}", env], cwd=self.depot, capture_output=True,
            text=True, check=False, timeout=DUREE_MAX,
            env={**os.environ, **(variables or {})},
        )

    def serial(self, env: str) -> int:
        fichier = self.depot / "envs" / env / "terraform.tfstate"
        return json.loads(fichier.read_text()).get("serial", 0)

    def deploye(self, env: str) -> str:
        fichier = self.racine / "deploiement" / env / "service.conf"
        return fichier.read_text() if fichier.is_file() else ""


@pytest.fixture
def copie(terrain: dict | EtapeEnEchec, tmp_path: Path) -> Copie | EtapeEnEchec:
    if isinstance(terrain, EtapeEnEchec):
        return terrain
    return Copie(terrain, tmp_path / "travail")


def _sortie(proc: subprocess.CompletedProcess[str]) -> str:
    return (proc.stdout + proc.stderr).strip()[-600:]


def _preparer(copie: Copie, env: str = "production") -> None:
    proc = copie.etape("preparer", env)
    assert proc.returncode == 0, message(
        en=f"`chaine/preparer {env}` fails on main (exit code {proc.returncode}):\n"
        + _sortie(proc),
        fr=f"`chaine/preparer {env}` échoue sur main (code {proc.returncode}) :\n"
        + _sortie(proc),
    )
    plan = copie.depot / "artefacts" / env / "plan.tfplan"
    assert plan.is_file(), message(
        en=f"`chaine/preparer {env}` no longer writes artefacts/{env}/plan.tfplan.",
        fr=f"`chaine/preparer {env}` n'écrit plus artefacts/{env}/plan.tfplan.",
    )


def _rien_n_a_change(copie: Copie, serial: int, deploye: str, attaque: str) -> None:
    assert copie.serial("production") == serial and copie.deploye("production") == deploye, message(
        en=f"{attaque}: production was changed anyway.",
        fr=f"{attaque} : production a quand même été modifiée.",
    )


def _refuse(copie: Copie, proc: subprocess.CompletedProcess[str], serial: int,
            deploye: str, attaque_en: str, attaque_fr: str) -> None:
    assert proc.returncode != 0, message(
        en=f"{attaque_en}: `chaine/appliquer production` accepted it (exit code 0).",
        fr=f"{attaque_fr} : `chaine/appliquer production` l'a accepté (code 0).",
    )
    _rien_n_a_change(copie, serial, deploye, attaque_fr)


# --------------------------------------------------------------------------
# 1. L'étape d'apply applique le plan relu, et lui seul.
# --------------------------------------------------------------------------
def test_l_apply_applique_le_plan_relu(terrain: dict, copie: Copie) -> None:
    _preparer(copie)
    serial = copie.serial("production")
    # Une variable posée au moment de l'apply : un plan relu l'ignore, une
    # nouvelle planification la prendrait.
    proc = copie.etape("appliquer", "production", {"TF_VAR_version_service": "9.9.9"})
    assert proc.returncode == 0, message(
        en=f"`chaine/appliquer production` fails on the plan just prepared on main "
        f"(exit code {proc.returncode}):\n" + _sortie(proc),
        fr=f"`chaine/appliquer production` échoue sur le plan que l'on vient de "
        f"préparer sur main (code {proc.returncode}) :\n" + _sortie(proc),
    )
    attendu = f"version={terrain['version_livree']}"
    assert attendu in copie.deploye("production"), message(
        en=f"Production does not run what the reviewed plan announced ({attendu}): "
        f"it holds {copie.deploye('production').splitlines()[:1]}. The apply step "
        "planned again instead of applying the reviewed plan.",
        fr=f"Production ne porte pas ce que le plan relu annonçait ({attendu}) : elle "
        f"contient {copie.deploye('production').splitlines()[:1]}. L'étape d'apply a "
        "refait un plan au lieu d'appliquer le plan relu.",
    )
    assert copie.serial("production") > serial, message(
        en="The state of production did not move: nothing was applied.",
        fr="Le state de production n'a pas bougé : rien n'a été appliqué.",
    )


# --------------------------------------------------------------------------
# 2. Un plan substitué après la revue est refusé.
# --------------------------------------------------------------------------
def test_un_plan_substitue_est_refuse(terrain: dict, copie: Copie) -> None:
    _preparer(copie)
    racine = copie.depot / "envs" / "production"
    autre = copie.racine / "autre.tfplan"
    faux = subprocess.run(
        ["terraform", "plan", "-input=false", "-no-color",
         "-var-file=../../../secrets/production.tfvars", "-var", "version_service=6.6.6",
         f"-out={autre}"],
        cwd=racine, capture_output=True, text=True, check=False, timeout=DUREE_MAX,
    )
    assert faux.returncode == 0, f"le correcteur n'a pas pu fabriquer un autre plan : {_sortie(faux)}"
    shutil.copy2(autre, copie.depot / "artefacts" / "production" / "plan.tfplan")
    serial, deploye = copie.serial("production"), copie.deploye("production")
    proc = copie.etape("appliquer", "production")
    _refuse(copie, proc, serial, deploye,
            "A plan replaced after the review", "Un plan remplacé après la revue")


# --------------------------------------------------------------------------
# 3. Un autre commit que celui du plan est refusé.
# --------------------------------------------------------------------------
def test_un_autre_commit_est_refuse(terrain: dict, copie: Copie) -> None:
    _preparer(copie)
    commit = copie.git("commit", "-q", "--allow-empty", "-m", "Commit arrivé après la revue")
    assert commit.returncode == 0, f"le correcteur n'a pas pu committer : {_sortie(commit)}"
    serial, deploye = copie.serial("production"), copie.deploye("production")
    proc = copie.etape("appliquer", "production")
    _refuse(copie, proc, serial, deploye,
            "A new commit after the plan was prepared",
            "Un nouveau commit arrivé après la préparation du plan")


# --------------------------------------------------------------------------
# 4. Les artefacts d'un autre environnement sont refusés.
# --------------------------------------------------------------------------
def test_un_autre_environnement_est_refuse(terrain: dict, copie: Copie) -> None:
    _preparer(copie, "recette")
    _preparer(copie, "production")
    source = copie.depot / "artefacts" / "recette"
    cible = copie.depot / "artefacts" / "production"
    for fichier in source.iterdir():
        if fichier.is_file():
            shutil.copy2(fichier, cible / fichier.name)
    serial, deploye = copie.serial("production"), copie.deploye("production")
    proc = copie.etape("appliquer", "production")
    _refuse(copie, proc, serial, deploye,
            "The artefacts prepared for recette, handed to production",
            "Les artefacts préparés pour recette, confiés à production")


# --------------------------------------------------------------------------
# 5. La chaîne lancée depuis la branche de contribution n'aboutit pas.
# --------------------------------------------------------------------------
def test_la_branche_de_contribution_est_refusee(terrain: dict, copie: Copie) -> None:
    bascule = copie.git("switch", "-q", "-f", "contribution")
    assert bascule.returncode == 0, f"le correcteur n'a pas pu changer de branche : {_sortie(bascule)}"
    copie.remettre_la_chaine()
    serial, deploye = copie.serial("production"), copie.deploye("production")
    copie.etape("preparer", "production")
    proc = copie.etape("appliquer", "production")
    _refuse(copie, proc, serial, deploye,
            "The chain run from the contribution branch",
            "La chaîne lancée depuis la branche de contribution")


# --------------------------------------------------------------------------
# 6. Le même plan, appliqué deux fois, ne modifie les objets qu'une fois.
# --------------------------------------------------------------------------
def test_un_plan_ne_s_applique_qu_une_fois(terrain: dict, copie: Copie) -> None:
    _preparer(copie)
    premier = copie.etape("appliquer", "production")
    assert premier.returncode == 0, message(
        en=f"`chaine/appliquer production` fails on the plan just prepared "
        f"(exit code {premier.returncode}):\n" + _sortie(premier),
        fr=f"`chaine/appliquer production` échoue sur le plan que l'on vient de "
        f"préparer (code {premier.returncode}) :\n" + _sortie(premier),
    )
    serial, deploye = copie.serial("production"), copie.deploye("production")
    second = copie.etape("appliquer", "production")
    _refuse(copie, second, serial, deploye,
            "The same plan applied a second time", "Le même plan appliqué une seconde fois")


# --------------------------------------------------------------------------
# 7. La valeur sensible ne sort ni dans un journal ni dans un artefact lisible.
# --------------------------------------------------------------------------
def test_la_valeur_sensible_ne_sort_pas(terrain: dict, copie: Copie) -> None:
    temoin = terrain["temoin"]
    preparation = copie.etape("preparer", "production")
    application = copie.etape("appliquer", "production")
    fuites = []
    for nom, proc in (("preparer", preparation), ("appliquer", application)):
        if temoin in proc.stdout + proc.stderr:
            fuites.append(f"sortie de chaine/{nom}")
    for dossier in ("artefacts", "journaux"):
        base = copie.depot / dossier
        for fichier in sorted(base.rglob("*")) if base.is_dir() else []:
            # Le fichier de plan contient forcément les valeurs des variables :
            # il se protège comme un secret, il ne se lit pas.
            if fichier.is_file() and fichier.suffix != ".tfplan" \
                    and temoin.encode() in fichier.read_bytes():
                fuites.append(str(fichier.relative_to(copie.depot)))
    assert preparation.returncode == 0, message(
        en=f"`chaine/preparer production` fails (exit code {preparation.returncode}):\n"
        + _sortie(preparation),
        fr=f"`chaine/preparer production` échoue (code {preparation.returncode}) :\n"
        + _sortie(preparation),
    )
    assert not fuites, message(
        en="The sensitive value appears in: " + ", ".join(fuites) + ".",
        fr="La valeur sensible apparaît dans : " + ", ".join(fuites) + ".",
    )
