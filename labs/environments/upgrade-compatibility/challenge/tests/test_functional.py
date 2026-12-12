"""Tests fonctionnels du lab « monter Terraform, un provider et un module par étapes ».

La préparation applique deux racines, `dev` et `preprod`, avec hashicorp/vault
5.9.0, hashicorp/random 3.8.1 dans le lock file et le module `coffre` au tag
v1.0.0 d'un dépôt Git local. Elle pose l'ancien binaire Terraform 1.16.7 dans
`ancien/terraform`.

Aucun test n'ouvre les `.tf` de l'apprenant. Tout se lit dans le lock file,
dans `.terraform/modules/modules.json`, dans le state, dans Vault, et dans
les réponses des deux binaires.

La préparation retient dans `$LAB_STATE_DIR/lab.json`, pour chaque racine,
l'accessor du montage et du jeton (Vault en tire un neuf à chaque création :
c'est le témoin qu'un objet n'a pas été recréé), le lineage et le serial du
state.

Versions mesurées : Terraform 1.17.3 et 1.16.7, hashicorp/vault 5.9.0 et
5.10.0, hashicorp/random 3.8.1, Vault 1.21.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from conftest import (
    EtapeEnEchec,
    exiger_workdir,
    message,
    terraform,
    workdir_lab,
)

pytestmark = pytest.mark.no_replay

WORKDIR = workdir_lab(__file__)
LAB_ID = "environments-upgrade-compatibility"
VAULT_ADDR = "http://127.0.0.1:8200"
VAULT_TOKEN = "root"  # noqa: S105 - jeton du Vault de dev du lab, pas un secret
RACINES = ["dev", "preprod"]


# ── Vault ────────────────────────────────────────────────────────────────────

def _vault(chemin: str, corps: dict | None = None) -> dict:
    donnees = json.dumps(corps).encode() if corps is not None else None
    req = urllib.request.Request(f"{VAULT_ADDR}/v1/{chemin}", data=donnees,
                                 headers={"X-Vault-Token": VAULT_TOKEN})
    with urllib.request.urlopen(req, timeout=5) as reponse:
        return json.loads(reponse.read())


def _accessor_montage(montage: str) -> str | None:
    entree = _vault("sys/mounts").get(f"{montage}/")
    return entree["accessor"] if entree else None


def _jeton_existe(accessor: str) -> bool:
    try:
        _vault("auth/token/lookup-accessor", {"accessor": accessor})
    except urllib.error.HTTPError:
        return False
    return True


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
    try:
        _vault("sys/mounts")
    except (urllib.error.URLError, OSError) as erreur:
        return EtapeEnEchec(message(
            en=f"Vault does not answer on {VAULT_ADDR} ({erreur}). Restart the lab "
            "with `dsoxlab run`.",
            fr=f"Vault ne répond pas sur {VAULT_ADDR} ({erreur}). Relancez le lab "
            "par `dsoxlab run`.",
        ))
    return json.loads(fichier.read_text())


def _state(racine: str) -> dict:
    fichier = WORKDIR / racine / "terraform.tfstate"
    return json.loads(fichier.read_text()) if fichier.is_file() else {}


def _versions_verrouillees(racine: str) -> dict[str, str]:
    fichier = WORKDIR / racine / ".terraform.lock.hcl"
    texte = fichier.read_text() if fichier.is_file() else ""
    return dict(re.findall(r'provider "registry\.terraform\.io/hashicorp/(\w+)" \{\s+version\s+= "([^"]+)"',
                           texte))


def _changement_applique(terrain: dict, racine: str) -> None:
    """Préalable des tests de préservation : un changement a été appliqué.

    Sans lui, « rien n'a été recréé » et « le plan est vide » seraient vrais dès
    le départ, avant tout travail : un test vert sur l'état initial ne mesure
    rien.
    """
    serial = _state(racine).get("serial", 0)
    assert serial > int(terrain["racines"][racine]["serial"]), message(
        en=f"Nothing has been applied in `{racine}` yet: its state is as the "
        "preparation left it.",
        fr=f"Rien n'a encore été appliqué dans `{racine}` : son state est tel que "
        "la préparation l'a laissé.",
    )


# --------------------------------------------------------------------------
# 1. Le lock file porte la version cible de Vault, et random n'a pas bougé.
# --------------------------------------------------------------------------
@pytest.mark.parametrize("racine", RACINES)
def test_le_lock_file_ne_monte_que_le_provider_prevu(terrain: dict, racine: str) -> None:
    verrou = _versions_verrouillees(racine)
    assert verrou.get("vault") == terrain["vault_cible"], message(
        en=f"The lock file of `{racine}` selects hashicorp/vault "
        f"{verrou.get('vault', 'nothing')}, not {terrain['vault_cible']}.",
        fr=f"Le lock file de `{racine}` retient hashicorp/vault "
        f"{verrou.get('vault', 'rien')}, pas {terrain['vault_cible']}.",
    )
    assert verrou.get("random") == terrain["random"], message(
        en=f"The lock file of `{racine}` now selects hashicorp/random "
        f"{verrou.get('random', 'nothing')} instead of {terrain['random']}: a "
        "provider you were not upgrading moved too.",
        fr=f"Le lock file de `{racine}` retient maintenant hashicorp/random "
        f"{verrou.get('random', 'rien')} au lieu de {terrain['random']} : un "
        "provider que vous ne montiez pas a bougé aussi.",
    )


# --------------------------------------------------------------------------
# 2. Le module est installé au nouveau tag.
# --------------------------------------------------------------------------
@pytest.mark.parametrize("racine", RACINES)
def test_le_module_est_au_nouveau_tag(terrain: dict, racine: str) -> None:
    fichier = WORKDIR / racine / ".terraform" / "modules" / "modules.json"
    modules = json.loads(fichier.read_text()).get("Modules", []) if fichier.is_file() else []
    sources = [m.get("Source", "") for m in modules if m.get("Key") == "coffre"]
    attendu = f"?ref={terrain['tag_cible']}"
    assert sources and sources[0].endswith(attendu), message(
        en=f"In `{racine}`, the `coffre` module is installed from "
        f"{sources[0] if sources else 'nowhere'}, not at tag {terrain['tag_cible']}.",
        fr=f"Dans `{racine}`, le module `coffre` est installé depuis "
        f"{sources[0] if sources else 'nulle part'}, pas au tag {terrain['tag_cible']}.",
    )


# --------------------------------------------------------------------------
# 3. Les objets distants sont ceux d'origine.
# --------------------------------------------------------------------------
@pytest.mark.parametrize("racine", RACINES)
def test_les_objets_distants_sont_ceux_d_origine(terrain: dict, racine: str) -> None:
    _changement_applique(terrain, racine)
    retenu = terrain["racines"][racine]
    actuel = _accessor_montage(f"facturation-{racine}")
    assert actuel == retenu["accessor_montage"], message(
        en=f"The `facturation-{racine}` mount no longer has its original accessor "
        f"({retenu['accessor_montage']}, now {actuel or 'no mount'}): it was "
        "deleted or recreated.",
        fr=f"Le montage `facturation-{racine}` n'a plus son accessor d'origine "
        f"({retenu['accessor_montage']}, maintenant {actuel or 'aucun montage'}) : il "
        "a été supprimé ou recréé.",
    )
    assert _jeton_existe(retenu["accessor_jeton"]), message(
        en=f"The service token of `{racine}` no longer exists in Vault: it was "
        "revoked or recreated.",
        fr=f"Le jeton de service de `{racine}` n'existe plus dans Vault : il a été "
        "révoqué ou recréé.",
    )


# --------------------------------------------------------------------------
# 4. Une photo du state a été prise avant la mutation.
# --------------------------------------------------------------------------
@pytest.mark.parametrize("racine", RACINES)
def test_une_photo_du_state_precede_la_mutation(terrain: dict, racine: str) -> None:
    dossier = WORKDIR / racine / "photos"
    photos = []
    for fichier in sorted(dossier.glob("*")) if dossier.is_dir() else []:
        try:
            photos.append(json.loads(fichier.read_text()))
        except (OSError, ValueError):
            continue
    assert photos, message(
        en=f"`{racine}/photos/` holds no state snapshot.",
        fr=f"`{racine}/photos/` ne contient aucune photo du state.",
    )
    actuel = _state(racine)
    valables = [p for p in photos
                if p.get("lineage") == actuel.get("lineage")
                and p.get("serial", 0) < actuel.get("serial", 0)]
    assert valables, message(
        en=f"No snapshot in `{racine}/photos/` was taken before the last change: "
        "none has the current lineage with a lower serial than the state.",
        fr=f"Aucune photo de `{racine}/photos/` n'a été prise avant le dernier "
        "changement : aucune n'a le lineage courant avec un serial inférieur à "
        "celui du state.",
    )


# --------------------------------------------------------------------------
# 5. Le state est le même, et il a avancé.
# --------------------------------------------------------------------------
@pytest.mark.parametrize("racine", RACINES)
def test_le_state_garde_son_lineage_et_avance(terrain: dict, racine: str) -> None:
    retenu = terrain["racines"][racine]
    etat = _state(racine)
    assert etat, message(
        en=f"`{racine}/terraform.tfstate` has disappeared.",
        fr=f"`{racine}/terraform.tfstate` a disparu.",
    )
    assert etat.get("lineage") == retenu["lineage"], message(
        en=f"The state of `{racine}` no longer has its original lineage: it was "
        "replaced by a new state.",
        fr=f"Le state de `{racine}` n'a plus son lineage d'origine : il a été "
        "remplacé par un state neuf.",
    )
    assert etat.get("serial", 0) > int(retenu["serial"]), message(
        en=f"The serial of the state of `{racine}` is still {etat.get('serial')}: "
        "nothing has been applied.",
        fr=f"Le serial du state de `{racine}` vaut toujours {etat.get('serial')} : "
        "rien n'a été appliqué.",
    )


# --------------------------------------------------------------------------
# 6. L'ancien binaire est refusé par la configuration.
# --------------------------------------------------------------------------
@pytest.mark.parametrize("racine", RACINES)
def test_l_ancien_binaire_est_refuse(terrain: dict, racine: str) -> None:
    ancien = WORKDIR / "ancien" / "terraform"
    assert ancien.is_file(), message(
        en="`ancien/terraform` has disappeared: run `dsoxlab reset` to get it back.",
        fr="`ancien/terraform` a disparu : `dsoxlab reset` le remet en place.",
    )
    proc = subprocess.run(
        [str(ancien), "plan", "-input=false", "-lock=false", "-refresh=false", "-no-color"],
        cwd=WORKDIR / racine, capture_output=True, text=True, check=False,
    )
    sortie = proc.stdout + proc.stderr
    assert proc.returncode != 0 and "Unsupported Terraform Core version" in sortie, message(
        en=f"Terraform {terrain['ancien']} still accepts the configuration of "
        f"`{racine}` (exit code {proc.returncode}).",
        fr=f"Terraform {terrain['ancien']} accepte encore la configuration de "
        f"`{racine}` (code {proc.returncode}).",
    )


# --------------------------------------------------------------------------
# 7. Un plan rejoué par le correcteur ne propose plus rien.
# --------------------------------------------------------------------------
@pytest.mark.parametrize("racine", RACINES)
def test_un_nouveau_plan_ne_propose_aucun_changement(terrain: dict, racine: str) -> None:
    _changement_applique(terrain, racine)
    proc = terraform("plan", "-detailed-exitcode", "-input=false", "-lock=false",
                     "-no-color", cwd=WORKDIR / racine)
    assert proc.returncode == 0, message(
        en=f"A new plan in `{racine}` still proposes changes or fails (exit code "
        f"{proc.returncode}).\n" + (proc.stdout + proc.stderr).strip()[-600:],
        fr=f"Un nouveau plan dans `{racine}` propose encore des changements ou "
        f"échoue (code {proc.returncode}).\n" + (proc.stdout + proc.stderr).strip()[-600:],
    )
