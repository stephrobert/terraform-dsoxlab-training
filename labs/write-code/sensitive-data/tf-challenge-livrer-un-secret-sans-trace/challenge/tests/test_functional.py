"""test_functional.py : write-code/sensitive-data/tf-challenge-livrer-un-secret-sans-trace

Challenge du module « Écrire du code : protéger et soigner le code ». Cinq
contrôles, un par état, lus dans Vault (API HTTP), dans le state, dans un plan
sauvegardé par le correcteur et sur le disque :

1. le secret de l'application porte un mot de passe et le jeton ACTUEL du
   partenaire, celui qui est rangé dans Vault ;
2. ni le mot de passe ni le jeton n'atteignent le state, outputs compris ;
3. ni l'un ni l'autre n'apparaissent dans un plan sauvegardé ;
4. le mot de passe a tourné par une nouvelle version de l'envoi, sans que le
   secret ait été recréé ;
5. aucun fichier du dossier ne porte un secret, l'ancien jeton compris.

La fiche 3.6 prévoyait un sixième contrôle, « l'output qui dérive du secret est
marqué sensitive ». Il contredit le contrôle 2 : un output est écrit dans le
state, même masqué. Il est fondu dans le contrôle 2, qui refuse tout output
porteur d'un secret.

La préparation (`setup.yaml`) retient dans `$LAB_STATE_DIR/challenge.json` la
date de création et la version du secret de l'application après l'apply de
départ, et l'ancien jeton. Au départ, les cinq contrôles échouent.
"""

from __future__ import annotations

import json
import os
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from conftest import EtapeEnEchec, exiger_workdir, message, terraform, workdir_lab

pytestmark = pytest.mark.no_replay

WORKDIR = workdir_lab(__file__)
LAB_ID = "tf-challenge-livrer-un-secret-sans-trace"
VAULT_ADDR = "http://127.0.0.1:8200"
VAULT_TOKEN = "root"  # noqa: S105 - jeton du Vault de dev du lab, pas un secret
CIBLE = "secret/facturation/config"
SOURCE = "secret/partenaires/facturation"
LONGUEUR = 24


# ── Vault ────────────────────────────────────────────────────────────────────

def _vault(chemin: str) -> dict:
    req = urllib.request.Request(f"{VAULT_ADDR}/v1/{chemin}",
                                 headers={"X-Vault-Token": VAULT_TOKEN})
    with urllib.request.urlopen(req, timeout=5) as reponse:
        return json.loads(reponse.read())


def _kv(chemin: str, version: int | None = None) -> dict:
    montage, nom = chemin.split("/", 1)
    suffixe = f"?version={version}" if version else ""
    return _vault(f"{montage}/data/{nom}{suffixe}")["data"]["data"]


def _metadonnees(chemin: str) -> dict:
    montage, nom = chemin.split("/", 1)
    return _vault(f"{montage}/metadata/{nom}")["data"]


# ── Ce que la préparation a retenu, et les secrets du moment ─────────────────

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


@pytest.fixture(scope="module")
def secrets(terrain: dict | EtapeEnEchec) -> dict | EtapeEnEchec:
    """Le mot de passe et le jeton du moment, lus dans Vault."""
    if isinstance(terrain, EtapeEnEchec):
        return terrain
    try:
        cible = _kv(CIBLE)
        source = _kv(SOURCE)
    except (urllib.error.URLError, OSError, KeyError) as erreur:
        return EtapeEnEchec(message(
            en=f"Vault does not answer, or `{CIBLE}` is missing ({erreur}). "
            "Restart the challenge with `dsoxlab run`.",
            fr=f"Vault ne répond pas, ou `{CIBLE}` manque ({erreur}). Relancez le "
            "challenge par `dsoxlab run`.",
        ))
    return {"mot_de_passe": str(cible.get("mot_de_passe", "")),
            "jeton_cible": str(cible.get("jeton", "")),
            "jeton": str(source["jeton"]),
            "jeton_perime": str(terrain.get("jeton_perime", ""))}


def _fuites(texte: str, secrets: dict, cles: tuple[str, ...]) -> list[str]:
    return [cle for cle in cles if secrets[cle] and secrets[cle] in texte]


NOMS = {"mot_de_passe": ("the password", "le mot de passe"),
        "jeton": ("the current token", "le jeton actuel"),
        "jeton_perime": ("the old token", "l'ancien jeton")}


def _nommer(cles: list[str], langue: int) -> str:
    return ", ".join(NOMS[c][langue] for c in cles)


# --------------------------------------------------------------------------
# 1. Le secret de l'application porte un mot de passe et le jeton actuel.
# --------------------------------------------------------------------------
def test_la_cible_porte_le_mot_de_passe_et_le_jeton_actuel(secrets: dict) -> None:
    mot_de_passe = secrets["mot_de_passe"]
    assert len(mot_de_passe) >= LONGUEUR, message(
        en=f"`{CIBLE}` holds no password of at least {LONGUEUR} characters "
        f"(found {len(mot_de_passe)}).",
        fr=f"`{CIBLE}` ne porte pas de mot de passe d'au moins {LONGUEUR} "
        f"caractères ({len(mot_de_passe)} trouvés).",
    )
    assert secrets["jeton_cible"] == secrets["jeton"], message(
        en=f"The token in `{CIBLE}` is not the one the partner stored in "
        f"`{SOURCE}`: the application would call the payment API with an "
        "outdated token.",
        fr=f"Le jeton de `{CIBLE}` n'est pas celui que le partenaire a rangé dans "
        f"`{SOURCE}` : l'application appellerait l'API de paiement avec un jeton "
        "périmé.",
    )


# --------------------------------------------------------------------------
# 2. Aucun secret dans le state, outputs compris.
# --------------------------------------------------------------------------
def test_aucun_secret_dans_le_state(secrets: dict) -> None:
    proc = terraform("state", "pull", cwd=WORKDIR)
    assert proc.returncode == 0 and proc.stdout.strip(), message(
        en="No state can be read: the configuration has not been applied.",
        fr="Aucun state lisible : la configuration n'a pas été appliquée.",
    )
    fuites = _fuites(proc.stdout, secrets, ("mot_de_passe", "jeton"))
    assert not fuites, message(
        en=f"The state holds {_nommer(fuites, 0)}. Anyone who reads it reads the "
        "secret, whether it is marked `sensitive` or not.",
        fr=f"Le state contient {_nommer(fuites, 1)}. Qui le lit lit le secret, "
        "qu'il soit marqué `sensitive` ou non.",
    )


# --------------------------------------------------------------------------
# 3. Aucun secret dans un plan sauvegardé.
# --------------------------------------------------------------------------
def test_aucun_secret_dans_le_plan_sauvegarde(secrets: dict) -> None:
    with tempfile.TemporaryDirectory() as dossier:
        plan = f"{dossier}/controle.tfplan"
        proc = terraform("plan", "-input=false", "-no-color", "-lock=false",
                         f"-out={plan}", cwd=WORKDIR)
        if proc.returncode != 0:
            raise EtapeEnEchec(message(
                en=f"`terraform plan -out` fails.\n{proc.stderr[-1500:]}",
                fr=f"`terraform plan -out` échoue.\n{proc.stderr[-1500:]}",
            ))
        show = terraform("show", "-json", plan, cwd=WORKDIR)
    fuites = _fuites(show.stdout, secrets, ("mot_de_passe", "jeton"))
    assert show.returncode == 0 and not fuites, message(
        en=f"A saved plan holds {_nommer(fuites, 0)}: `terraform show -json` "
        "prints it in clear text.",
        fr=f"Un plan sauvegardé contient {_nommer(fuites, 1)} : `terraform show "
        "-json` l'affiche en clair.",
    )


# --------------------------------------------------------------------------
# 4. Le mot de passe a tourné, sans recréer le secret.
# --------------------------------------------------------------------------
def test_la_rotation_garde_le_secret(terrain: dict, secrets: dict) -> None:
    meta = _metadonnees(CIBLE)
    assert meta["created_time"] == terrain["cree_le"], message(
        en=f"`{CIBLE}` was created again ({meta['created_time']}, instead of "
        f"{terrain['cree_le']}): its history is lost. The secret must be updated, "
        "not recreated.",
        fr=f"`{CIBLE}` a été recréé ({meta['created_time']}, au lieu de "
        f"{terrain['cree_le']}) : son historique est perdu. Le secret doit être "
        "mis à jour, pas recréé.",
    )
    version = int(meta["current_version"])
    attendue = int(terrain["version"]) + 2
    assert version >= attendue, message(
        en=f"`{CIBLE}` is at version {version}. Expected at least {attendue}: one "
        "write for the rework, then one for the rotation.",
        fr=f"`{CIBLE}` est en version {version}. Au moins {attendue} attendue : une "
        "écriture pour la reprise, puis une pour la rotation.",
    )
    precedent = str(_kv(CIBLE, version - 1).get("mot_de_passe", ""))
    assert precedent != secrets["mot_de_passe"], message(
        en=f"The password of `{CIBLE}` is the same in versions {version - 1} and "
        f"{version}: it did not rotate.",
        fr=f"Le mot de passe de `{CIBLE}` est le même en versions {version - 1} et "
        f"{version} : il n'a pas tourné.",
    )
    proc = terraform("show", "-json", "-no-color", cwd=WORKDIR)
    ressources = json.loads(proc.stdout).get("values", {}).get("root_module", {}) \
        .get("resources", []) if proc.returncode == 0 and proc.stdout.strip() else []
    versions = [r["values"].get("data_json_wo_version") for r in ressources
                if r["type"] == "vault_kv_secret_v2" and r["mode"] == "managed"]
    assert any(isinstance(v, int) and v >= 2 for v in versions), message(
        en="No `vault_kv_secret_v2` in the state carries a write-only version of 2 "
        f"or more (found {versions}): the rotation did not go through a new "
        "version of the write.",
        fr="Aucun `vault_kv_secret_v2` du state ne porte une version d'envoi "
        f"write-only de 2 ou plus ({versions} trouvé) : la rotation n'est pas "
        "passée par une nouvelle version de l'envoi.",
    )


# --------------------------------------------------------------------------
# 5. Aucun fichier du dossier ne porte un secret.
# --------------------------------------------------------------------------
def test_aucun_fichier_ne_porte_de_secret(secrets: dict) -> None:
    fautifs: dict[str, list[str]] = {}
    for fichier in sorted(WORKDIR.rglob("*")):
        relatif = fichier.relative_to(WORKDIR)
        if not fichier.is_file() or relatif.parts[0] == ".terraform":
            continue
        texte = fichier.read_bytes().decode("utf-8", errors="replace")
        fuites = _fuites(texte, secrets, ("mot_de_passe", "jeton", "jeton_perime"))
        if fuites:
            fautifs[str(relatif)] = fuites
    assert not fautifs, message(
        en="These files hold a secret: " + "; ".join(
            f"`{f}` ({_nommer(c, 0)})" for f, c in fautifs.items()) + ".",
        fr="Ces fichiers portent un secret : " + " ; ".join(
            f"`{f}` ({_nommer(c, 1)})" for f, c in fautifs.items()) + ".",
    )
