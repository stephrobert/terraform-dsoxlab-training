"""
Configuration pytest globale pour le repo terraform-dsoxlab-training.

Tous les labs sont de type `shell` : ils s'exécutent dans `challenge/work` sur
la machine de l'apprenant, où `terraform` (ou `tofu`) est sur le PATH. Il n'y a
NI control node NI VM à provisionner (pas de `dsoxlab provision`), donc pas de
testinfra ni de ssh_config ici — un test de lab pilote directement terraform
dans son workdir et assère l'état via la sortie JSON structurée.

Helpers communs exposés aux tests : `terraform(*args, cwd=...)`, `show_json()`,
`output_json()` et `workdir_lab()`.

Le suivi d'avancement est assuré par la CLI dsoxlab externe
(`uv tool install dsoxlab`), qui enregistre les résultats de `dsoxlab check`
dans `<repo>/.dsoxlab.db`.
"""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent
LABS_ROOT = REPO_ROOT / "labs"
SOLUTIONS_ROOT = REPO_ROOT / "solution"
VAULT_PASS = REPO_ROOT / ".vault-pass"


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "no_replay: le lab s'orchestre lui-même, ne pas rejouer la solution "
        "de référence avant ses tests (voir la fixture _apply_lab_state).",
    )


def message(en: str, fr: str) -> str:
    """Le message d'une assertion, dans la langue de l'apprenant.

    Pourquoi ce helper
    ------------------

    Quand un test échoue, `dsoxlab check` affiche le **message écrit par
    l'auteur** : c'est la seule consigne que l'apprenant reçoit à cet instant.
    Or tout le reste du catalogue existe dans les deux langues (`README.md` et
    `README.fr.md`), et ce texte-là ne peut pas : le contrat dsoxlab impose un
    nom de fichier unique, `challenge/tests/test_functional.py`. Il n'y a donc
    pas de version anglaise possible par duplication, d'où ce choix à
    l'exécution. C'est la même solution que `hints.yaml`, qui porte depuis
    toujours un `text_en` et un `text_fr` côte à côte.

    Pourquoi ici et pas dans dsoxlab
    --------------------------------

    Un test de lab doit rester jouable par un simple `pytest`, sans l'outil
    installé : c'est le test de non-couplage du catalogue. Un
    `from dsoxlab… import` en tête d'un fichier de tests le casserait. dsoxlab
    ne reconnaît donc que la **forme** de l'appel, `message(en=…, fr=…)`.

    La langue vient de `DSOXLAB_LANG`, comme pour le reste de l'outil, et
    l'anglais est le défaut.

    Usage :

        from conftest import lab_host, message

        assert f.exists, message(
            en="/etc/myapp is missing. Create it with ansible.builtin.file.",
            fr="/etc/myapp est absent. Crée-le avec ansible.builtin.file.",
        )
    """
    langue = os.environ.get("DSOXLAB_LANG", "en").lower()
    return fr if langue.startswith("fr") else en


def workdir_lab(fichier_test: str | Path) -> Path:
    """Workdir du lab auquel appartient un fichier de test.

    Par défaut `<lab>/challenge/work`. La variable d'environnement
    `LAB_WORKDIR` la surcharge, ce dont se sert `scripts/verify-solutions.py`
    pour rejouer les mêmes tests contre la solution de référence.
    """
    surcharge = os.environ.get("LAB_WORKDIR")
    if surcharge:
        return Path(surcharge)
    return Path(fichier_test).resolve().parents[2] / "challenge" / "work"


def exiger_workdir(workdir: Path, lab_id: str) -> None:
    """Arrête proprement le test quand le workdir n'existe pas.

    La distinction est volontaire, et c'est elle qui rend la suite lisible :

    - **lab simplement pas joué** : on SKIPPE. Un `pytest` lancé à la racine du
      dépôt ne doit pas afficher des erreurs rouges pour des labs que personne
      n'a ouverts.
    - **workdir surchargé par `LAB_WORKDIR`** : on ÉCHOUE. Dans ce cas le
      répertoire devait être matérialisé par l'appelant, son absence est un
      vrai défaut et non un lab au repos.
    """
    if workdir.is_dir():
        return
    if os.environ.get("LAB_WORKDIR"):
        pytest.fail(
            f"LAB_WORKDIR pointe sur {workdir}, qui n'existe pas. "
            "L'appelant devait matérialiser ce répertoire avant de lancer les "
            "tests."
        )
    pytest.skip(
        f"Lab non joué : {workdir} est absent. "
        f"Lancez `dsoxlab run {lab_id}` pour poser l'état de départ."
    )


def terraform(*args: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    """Lance `terraform <args>` dans `cwd` et rend le process terminé.

    N'échoue pas tout seul (check=False) : c'est au test de décider si un code
    retour non nul est une erreur ou le résultat attendu (ex. `plan -detailed
    -exitcode`).
    """
    return subprocess.run(
        ["terraform", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def show_json(cwd: Path) -> dict:
    """État Terraform courant, structuré : `terraform show -json`.

    À préférer TOUJOURS au parsing de la sortie humaine pour assérer un état.
    """
    proc = terraform("show", "-json", cwd=cwd)
    proc.check_returncode()
    return json.loads(proc.stdout)


def output_json(cwd: Path) -> dict:
    """Outputs racine, structurés : `terraform output -json`."""
    proc = terraform("output", "-json", cwd=cwd)
    proc.check_returncode()
    return json.loads(proc.stdout)


def contrainte_admet(contrainte: str, version: str) -> bool:
    """Une version satisfait-elle une contrainte de version Terraform ?

    Opérateurs `=`, `!=`, `>`, `>=`, `<`, `<=` et `~>`, termes séparés par des
    virgules. `~> 0.9.0` admet 0.9.x ; `~> 0.9` admet 0.x à partir de 0.9.

    Pourquoi lire la contrainte dans la configuration et non dans le lock file :
    mesuré le 2026-12-03 sur Terraform 1.17.2, `terraform init` ne réécrit PAS
    les `constraints` du lock tant que la version verrouillée satisfait encore
    la nouvelle contrainte. Un apprenant qui initialise, PUIS déclare ou
    resserre une contrainte, garde l'ancienne dans le lock sans avoir rien raté.
    """
    def nombres(texte: str) -> tuple[int, ...]:
        return tuple(int(p) for p in texte.strip().split("."))

    v = nombres(version)
    for terme in (t.strip() for t in contrainte.split(",") if t.strip()):
        trouve = re.fullmatch(r"(~>|>=|<=|!=|=|>|<)?\s*([\d.]+)", terme)
        if not trouve:
            return False
        op, texte = trouve.groups()
        cible = nombres(texte)
        complete = cible + (0,) * (3 - len(cible))
        if op == "~>":
            haut = list(cible[:-1]) if len(cible) > 1 else [cible[0]]
            haut[-1] += 1
            ok = v >= complete and v[:len(haut)] < tuple(haut)
        else:
            ok = {
                None: v == complete, "=": v == complete, "!=": v != complete,
                ">": v > complete, ">=": v >= complete,
                "<": v < complete, "<=": v <= complete,
            }[op]
        if not ok:
            return False
    return True


# ── Une étape refusée par Terraform est un échec, pas une erreur ─────────────


class EtapeEnEchec(Exception):
    """Une étape de préparation (init, apply, plan…) que Terraform a refusée.

    Pourquoi cette classe
    ---------------------

    Une fixture qui appelle `pytest.fail` échoue dans la phase *setup*. pytest
    la compte comme une ERREUR, et dsoxlab affiche alors tous les critères qui
    en dépendent « non évalués ». Or un `init` ou un `apply` refusé n'est pas
    une panne de l'outillage : c'est la configuration de l'apprenant que
    Terraform rejette. Il faut que ce soit un ÉCHEC des tests concernés, avec
    le message qui nomme l'étape.

    Usage
    -----

    Une fixture ne lève pas : elle RENVOIE l'échec.

        @pytest.fixture(scope="module")
        def applique() -> Path | EtapeEnEchec:
            init = terraform("init", "-input=false", "-no-color", cwd=WORKDIR)
            if init.returncode != 0:
                return EtapeEnEchec(message(en="…", fr="…"))
            return WORKDIR

    Un helper appelé par une fixture et par des tests peut LEVER l'échec : la
    fixture l'attrape et le renvoie, et un test qui le reçoit en direct échoue
    pareil. Le hook `pytest_pyfunc_call` ci-dessous fait le reste, dans la
    phase *call* : tout test qui reçoit un `EtapeEnEchec`, ou dont le corps en
    lève un, échoue avec ce message.

    Une fixture qui dépend d'une autre renvoie tel quel l'échec qu'elle reçoit.
    `exiger_workdir` garde son `pytest.fail` : un workdir absent sous
    `LAB_WORKDIR` est une faute de l'appelant, pas de l'apprenant.
    """


@pytest.hookimpl(wrapper=True)
def pytest_pyfunc_call(pyfuncitem: pytest.Function):
    """Transforme un `EtapeEnEchec` reçu ou levé en échec du test, message compris.

    Pas de `pytrace=False` : pytest n'écrirait plus la ligne `E   Failed: …`,
    et c'est elle que dsoxlab lit pour montrer le message d'un lab ordinaire
    (mesuré sur dsoxlab 0.11.3 : sans elle, le critère s'affiche sans cause).
    """
    for valeur in pyfuncitem.funcargs.values():
        if isinstance(valeur, EtapeEnEchec):
            pytest.fail(str(valeur))
    try:
        return (yield)
    except EtapeEnEchec as echec:
        pytest.fail(str(echec))


# ── Rejeu de la solution de référence avant les tests (mode formateur) ───────
#
# Même mécanisme que le dépôt ansible-training : une fixture autouse pose l'état
# de départ de chaque lab (fixtures + solution déchiffrée) dans `challenge/work`
# AVANT ses tests, de sorte que `pytest labs/` (via scripts/test-all.sh) joue
# réellement TOUS les labs au lieu de tous les skipper. Adapté à Terraform :
# « poser la solution » = copier les fixtures à plat puis déchiffrer la solution
# par-dessus (le test lance ensuite `terraform apply` lui-même).


def _dechiffrer(fichier: Path) -> bytes:
    """Contenu en clair d'un fichier de solution chiffré par ansible-vault."""
    proc = subprocess.run(
        ["ansible-vault", "view", "--vault-password-file", str(VAULT_PASS), str(fichier)],
        capture_output=True, check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"Déchiffrement impossible pour {fichier.name} : "
            f"{proc.stderr.decode(errors='replace').strip()}"
        )
    return proc.stdout


SCRIPT_SOLUTION = "solution.sh"


def _jouer_script_de_solution(work: Path) -> None:
    """Exécute `solution.sh` s'il a été posé, puis le retire du workdir.

    Certains labs ne se corrigent PAS en écrivant des fichiers. « Enregistre un
    plan avec `-out`, relis-le en JSON, applique ce plan-là » produit des
    artefacts qui dépendent du state : aucune solution faite de fichiers ne peut
    les fournir, et le sens « 100 » de ces labs n'était donc pas jouable.

    Le script est chiffré comme le reste de la solution, joué DANS le workdir,
    et retiré ensuite : il est le moyen d'atteindre l'état attendu, il n'en fait
    pas partie. Un test qui le trouverait encore là mesurerait le mauvais objet.

    Son échec est bruyant. Une solution de référence qui casse en silence
    rendrait tous les tests du lab rouges sans dire pourquoi, et c'est
    exactement le genre de diagnostic qui coûte une journée.
    """
    script = work / SCRIPT_SOLUTION
    if not script.is_file():
        return
    proc = subprocess.run(
        ["bash", SCRIPT_SOLUTION],
        cwd=work, capture_output=True, text=True, check=False,
    )
    script.unlink()
    if proc.returncode != 0:
        raise RuntimeError(
            f"La solution de référence a échoué (code {proc.returncode}).\n"
            f"--- stdout ---\n{proc.stdout[-2000:]}\n"
            f"--- stderr ---\n{proc.stderr[-2000:]}"
        )


def _materialiser_solution(lab_root: Path) -> None:
    """Copie les fixtures, déchiffre la solution, puis joue son script.

    Reproduit à l'identique l'aplatissement du runtime shell de dsoxlab et le
    comportement de scripts/verify-solutions.py, mais dans le workdir réel.
    """
    work = lab_root / "challenge" / "work"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)

    fixtures = lab_root / "fixtures"
    if fixtures.is_dir():
        for fichier in sorted(fixtures.rglob("*")):
            if fichier.is_file():
                cible = work / fichier.relative_to(fixtures)
                cible.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(fichier, cible)

    lab_rel = lab_root.relative_to(LABS_ROOT)
    sol_dir = SOLUTIONS_ROOT / lab_rel
    for chiffre in sorted(sol_dir.rglob("*")):
        if chiffre.is_file():
            cible = work / chiffre.relative_to(sol_dir)
            cible.parent.mkdir(parents=True, exist_ok=True)
            cible.write_bytes(_dechiffrer(chiffre))

    _jouer_script_de_solution(work)


@pytest.fixture(scope="module", autouse=True)
def _apply_lab_state(request: pytest.FixtureRequest) -> None:
    """Pose la solution de référence du lab avant ses tests (mode formateur).

    Désactivée dans trois cas, à ne pas confondre :

    - `LAB_NO_REPLAY=1` : mode APPRENANT, posé par `dsoxlab check`. On note le
      travail de l'apprenant, on ne rejoue rien par-dessus.
    - `LAB_WORKDIR` défini : `scripts/verify-solutions.py` matérialise déjà la
      solution dans son propre répertoire temporaire, il ne faut pas toucher au
      `challenge/work` de l'apprenant en parallèle.
    - marqueur `@pytest.mark.no_replay` : le lab s'orchestre lui-même.

    No-op quand le lab n'a pas de solution de référence sous `solution/` (labs
    squelette) : leurs tests skippent d'eux-mêmes.
    """
    if os.environ.get("LAB_NO_REPLAY") == "1":
        return
    if os.environ.get("LAB_WORKDIR"):
        return
    if request.node.get_closest_marker("no_replay"):
        return

    test_path = Path(str(request.fspath)).resolve()
    # <lab>/challenge/tests/test_*.py → parents[2] == <lab>
    lab_root = test_path.parents[2]
    if not (lab_root / "lab.yaml").is_file():
        return
    if not (SOLUTIONS_ROOT / lab_root.relative_to(LABS_ROOT)).is_dir():
        return  # lab sans solution de référence : le test skippe de lui-même

    if not VAULT_PASS.is_file():
        pytest.skip(
            ".vault-pass absent : la solution chiffrée ne peut pas être rejouée."
        )
    _materialiser_solution(lab_root)
