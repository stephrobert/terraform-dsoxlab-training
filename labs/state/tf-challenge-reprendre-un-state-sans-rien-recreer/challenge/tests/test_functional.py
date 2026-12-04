"""test_functional.py : state/tf-challenge-reprendre-un-state-sans-rien-recreer

Challenge du module « State ». Sept contrôles, un par état, lus dans le state,
dans la configuration du backend, sur le disque et dans des plans :

1. les objets d'origine gardent leurs identifiants à leurs nouvelles adresses ;
2. aucune ancienne adresse ne reste, et un plan n'annonce rien ;
3. le jeton créé à la main est dans le state, avec sa valeur d'origine ;
4. le rapport 2025 n'est plus géré, et le fichier existe toujours ;
5. le state vit à l'emplacement donné par la configuration partielle, avec le
   lineage d'origine ;
6. la correction faite sur le disque est acceptée : le fichier la garde, le
   state la porte, et un plan refresh-only n'annonce rien ;
7. une sauvegarde d'avant la reprise porte le même lineage et un serial
   antérieur.

La préparation (`setup.yaml`) applique la version d'avant la réorganisation,
joue les changements faits à la main, installe le code réorganisé, et retient
dans `$LAB_STATE_DIR/challenge.json` ce que le correcteur doit savoir. Au
départ, le backend déclaré n'est pas initialisé : les sept contrôles échouent.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from conftest import EtapeEnEchec, exiger_workdir, message, terraform, workdir_lab

pytestmark = pytest.mark.no_replay

WORKDIR = workdir_lab(__file__)
LAB_ID = "tf-challenge-reprendre-un-state-sans-rien-recreer"
EMPLACEMENT = Path("etats") / "plateforme.tfstate"
CONFIG_BACKEND = "etat.local.tfbackend"
SAUVEGARDE = Path("sauvegardes") / "avant-reprise.tfstate"
CONSIGNE = Path("consigne") / "astreinte.txt"
ARCHIVE = Path("archive") / "rapport-2025.txt"
CONTENU_ARCHIVE = "Rapport d'exploitation 2025 : 3 incidents, 0 perte de données.\n"
ANCIENNES = ("random_pet.service", "random_id.instance", "local_file.archive")


# ── Ce que la préparation a retenu ───────────────────────────────────────────

@pytest.fixture(scope="module")
def terrain() -> dict | EtapeEnEchec:
    exiger_workdir(WORKDIR, LAB_ID)
    etat = os.environ.get("LAB_STATE_DIR")
    if not etat:
        return EtapeEnEchec(message(
            en="LAB_STATE_DIR missing: start the challenge with `dsoxlab run`, then "
            "grade it with `dsoxlab check`.",
            fr="LAB_STATE_DIR absent : lancez le challenge par `dsoxlab run`, puis "
            "notez-le par `dsoxlab check`.",
        ))
    fichier = Path(etat) / "challenge.json"
    if not fichier.is_file():
        return EtapeEnEchec(message(
            en=f"{fichier} missing: the preparation did not run (`dsoxlab run`).",
            fr=f"{fichier} absent : la préparation n'a pas tourné (`dsoxlab run`).",
        ))
    return json.loads(fichier.read_text())


# ── Lecture de l'état réel ───────────────────────────────────────────────────

def _state() -> dict:
    """Le state courant, tel que le backend initialisé le rend."""
    proc = terraform("state", "pull", cwd=WORKDIR)
    if proc.returncode != 0 or not proc.stdout.strip():
        raise EtapeEnEchec(message(
            en="`terraform state pull` fails: the backend declared in `backend.tf` "
            f"is not initialized.\n{proc.stderr[-800:]}",
            fr="`terraform state pull` échoue : le backend déclaré dans "
            f"`backend.tf` n'est pas initialisé.\n{proc.stderr[-800:]}",
        ))
    return json.loads(proc.stdout)


def _instances(etat: dict, type_: str, nom: str) -> dict:
    """Les instances d'une ressource gérée, par clé d'index."""
    for ressource in etat.get("resources", []):
        if ressource.get("mode") == "managed" and ressource["type"] == type_ \
                and ressource["name"] == nom:
            return {i.get("index_key"): i["attributes"] for i in ressource["instances"]}
    return {}


def _adresses(etat: dict) -> set[str]:
    return {f"{r['type']}.{r['name']}" for r in etat.get("resources", [])
            if r.get("mode") == "managed"}


def _code_plan(*options: str) -> tuple[int, str]:
    proc = terraform("plan", "-detailed-exitcode", "-input=false", "-no-color",
                     "-lock=false", *options, cwd=WORKDIR)
    return proc.returncode, (proc.stdout + proc.stderr)[-1500:]


# --------------------------------------------------------------------------
# 1. Les identifiants d'origine sont aux nouvelles adresses.
# --------------------------------------------------------------------------
def test_les_identifiants_sont_inchanges(terrain: dict) -> None:
    etat = _state()
    nom = _instances(etat, "random_pet", "nom").get(None, {}).get("id")
    assert nom == terrain["nom"], message(
        en=f"`random_pet.nom` holds {nom!r}, the service name was "
        f"{terrain['nom']!r}: it was recreated, or not moved.",
        fr=f"`random_pet.nom` porte {nom!r}, le nom du service était "
        f"{terrain['nom']!r} : il a été recréé, ou pas déplacé.",
    )
    noeuds = _instances(etat, "random_id", "noeud")
    for cle, identifiant in sorted(terrain["noeuds"].items()):
        trouve = noeuds.get(cle, {}).get("hex")
        assert trouve == identifiant, message(
            en=f"`random_id.noeud[\"{cle}\"]` holds {trouve!r}, the node had "
            f"{identifiant!r}: it was recreated, or not moved.",
            fr=f"`random_id.noeud[\"{cle}\"]` porte {trouve!r}, le nœud avait "
            f"{identifiant!r} : il a été recréé, ou pas déplacé.",
        )


# --------------------------------------------------------------------------
# 2. Plus aucune ancienne adresse, et un plan vide.
# --------------------------------------------------------------------------
def test_les_anciennes_adresses_ont_disparu_et_le_plan_est_vide() -> None:
    restantes = sorted(_adresses(_state()) & set(ANCIENNES))
    assert not restantes, message(
        en=f"The state still holds the old addresses {restantes}.",
        fr=f"Le state porte encore les anciennes adresses {restantes}.",
    )
    code, sortie = _code_plan()
    assert code == 0, message(
        en=f"`terraform plan -detailed-exitcode` returns {code}: the plan still "
        f"announces changes.\n{sortie}",
        fr=f"`terraform plan -detailed-exitcode` rend {code} : le plan annonce "
        f"encore des changements.\n{sortie}",
    )


# --------------------------------------------------------------------------
# 3. Le jeton créé à la main est géré, avec sa valeur d'origine.
# --------------------------------------------------------------------------
def test_le_jeton_cree_a_la_main_est_adopte(terrain: dict) -> None:
    jeton = _instances(_state(), "random_string", "jeton").get(None, {})
    assert jeton.get("result") == terrain["jeton"], message(
        en="`random_string.jeton` does not hold the token the team created by "
        f"hand (found {jeton.get('result')!r}): it must be taken over, not "
        "generated again.",
        fr="`random_string.jeton` ne porte pas le jeton que l'équipe a créé à la "
        f"main ({jeton.get('result')!r} trouvé) : il doit être repris, pas "
        "généré à nouveau.",
    )


# --------------------------------------------------------------------------
# 4. Le rapport 2025 n'est plus géré, et il est toujours là.
# --------------------------------------------------------------------------
def test_le_rapport_sort_de_la_gestion_sans_disparaitre() -> None:
    assert "local_file.archive" not in _adresses(_state()), message(
        en="`local_file.archive` is still in the state: Terraform still manages "
        "the 2025 report.",
        fr="`local_file.archive` est encore dans le state : Terraform gère encore "
        "le rapport 2025.",
    )
    fichier = WORKDIR / ARCHIVE
    assert fichier.is_file() and fichier.read_text() == CONTENU_ARCHIVE, message(
        en=f"`{ARCHIVE}` was deleted or changed: it must stay on the disk as it was.",
        fr=f"`{ARCHIVE}` a été supprimé ou modifié : il doit rester sur le disque "
        "tel quel.",
    )


# --------------------------------------------------------------------------
# 5. Le state vit à l'emplacement de la configuration partielle.
# --------------------------------------------------------------------------
def test_le_state_vit_dans_le_backend_designe(terrain: dict) -> None:
    exiger_workdir(WORKDIR, LAB_ID)
    config = WORKDIR / CONFIG_BACKEND
    assert config.is_file() and str(EMPLACEMENT) in config.read_text(), message(
        en=f"`{CONFIG_BACKEND}` is missing, or does not give `{EMPLACEMENT}`.",
        fr=f"`{CONFIG_BACKEND}` manque, ou ne donne pas `{EMPLACEMENT}`.",
    )
    dans_le_code = [f.name for f in sorted(WORKDIR.glob("*.tf"))
                    if str(EMPLACEMENT) in f.read_text()]
    assert not dans_le_code, message(
        en=f"The location of the state is written in {dans_le_code}: it must come "
        f"only from `{CONFIG_BACKEND}`.",
        fr=f"L'emplacement du state est écrit dans {dans_le_code} : il ne doit "
        f"venir que de `{CONFIG_BACKEND}`.",
    )
    initialise = WORKDIR / ".terraform" / "terraform.tfstate"
    backend = json.loads(initialise.read_text()).get("backend", {}) \
        if initialise.is_file() else {}
    chemin = (backend.get("config") or {}).get("path")
    assert backend.get("type") == "local" and chemin \
        and (WORKDIR / chemin).resolve() == (WORKDIR / EMPLACEMENT).resolve(), message(
        en=f"The initialized backend points to {chemin!r}, not to `{EMPLACEMENT}`: "
        f"run `terraform init` with `-backend-config={CONFIG_BACKEND}`.",
        fr=f"Le backend initialisé pointe {chemin!r}, pas `{EMPLACEMENT}` : lancez "
        f"`terraform init` avec `-backend-config={CONFIG_BACKEND}`.",
    )
    fichier = WORKDIR / EMPLACEMENT
    lineage = json.loads(fichier.read_text()).get("lineage") if fichier.is_file() else None
    assert lineage == terrain["lineage"], message(
        en=f"`{EMPLACEMENT}` has the lineage {lineage!r}, the original state had "
        f"{terrain['lineage']!r}: the state was started over instead of migrated.",
        fr=f"`{EMPLACEMENT}` porte le lineage {lineage!r}, le state d'origine "
        f"avait {terrain['lineage']!r} : le state a été recommencé au lieu d'être "
        "migré.",
    )


# --------------------------------------------------------------------------
# 6. La correction faite sur le disque est acceptée.
# --------------------------------------------------------------------------
def test_la_correction_du_disque_est_acceptee(terrain: dict) -> None:
    voulu = terrain["consigne"] + "\n"
    fichier = WORKDIR / CONSIGNE
    assert fichier.is_file() and fichier.read_text() == voulu, message(
        en=f"`{CONSIGNE}` no longer holds the correction made by hand "
        f"({terrain['consigne']!r}): it was overwritten.",
        fr=f"`{CONSIGNE}` ne porte plus la correction faite à la main "
        f"({terrain['consigne']!r}) : elle a été écrasée.",
    )
    contenu = _instances(_state(), "local_file", "consigne").get(None, {}).get("content")
    assert contenu == voulu, message(
        en=f"In the state, `local_file.consigne` holds {contenu!r}, not the "
        "correction: the state does not tell the truth about the file.",
        fr=f"Dans le state, `local_file.consigne` porte {contenu!r}, pas la "
        "correction : le state ne dit pas la vérité sur le fichier.",
    )
    code, sortie = _code_plan("-refresh-only")
    assert code == 0, message(
        en=f"`terraform plan -refresh-only -detailed-exitcode` returns {code}: the "
        f"state and the disk still differ.\n{sortie}",
        fr=f"`terraform plan -refresh-only -detailed-exitcode` rend {code} : le "
        f"state et le disque diffèrent encore.\n{sortie}",
    )


# --------------------------------------------------------------------------
# 7. Une sauvegarde d'avant la reprise existe.
# --------------------------------------------------------------------------
def test_une_sauvegarde_d_avant_la_reprise_existe(terrain: dict) -> None:
    fichier = WORKDIR / SAUVEGARDE
    try:
        sauvegarde = json.loads(fichier.read_text())
    except (OSError, ValueError):
        sauvegarde = {}
    assert sauvegarde.get("lineage") == terrain["lineage"], message(
        en=f"`{SAUVEGARDE}` is missing, unreadable, or not a copy of this state "
        f"(lineage {sauvegarde.get('lineage')!r}).",
        fr=f"`{SAUVEGARDE}` manque, est illisible, ou n'est pas une copie de ce "
        f"state (lineage {sauvegarde.get('lineage')!r}).",
    )
    courant = _state().get("serial", 0)
    assert sauvegarde.get("serial", courant) < courant \
        and "random_pet.service" in _adresses(sauvegarde), message(
        en=f"`{SAUVEGARDE}` (serial {sauvegarde.get('serial')}) is not a copy taken "
        f"before the takeover: the current state is at serial {courant}, and the "
        "backup must still hold the old addresses.",
        fr=f"`{SAUVEGARDE}` (serial {sauvegarde.get('serial')}) n'est pas une copie "
        f"prise avant la reprise : le state courant est au serial {courant}, et la "
        "sauvegarde doit porter encore les anciennes adresses.",
    )
