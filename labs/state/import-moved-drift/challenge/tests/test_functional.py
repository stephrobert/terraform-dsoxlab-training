"""test_functional.py : state/import-moved-drift

Lab « adopter une infrastructure et la refactorer sans la recréer ». Six
contrôles, lus dans Vault (API HTTP), dans le state et dans des plans enregistrés
par le correcteur, jamais dans les fichiers `.tf` :

1. le montage `paie`, créé à la main, est adopté à l'adresse
   `module.paie.vault_mount.this`, et son accessor est celui d'origine ;
2. le secret `paie/config` est géré, et son contenu n'a pas changé ;
3. la politique `paie-lecture` est gérée et garde son texte RÉEL, pas celui de
   la documentation : la dérive est réconciliée en alignant le code ;
4. le montage `archives` a quitté l'adresse racine pour
   `module.archives.vault_mount.this` sans être recréé : même accessor, et le
   rapport rangé dedans est toujours là ;
5. plus aucun changement en attente : `plan -detailed-exitcode` rend 0 ;
6. contrôle de comportement : la même configuration, planifiée dans un dossier
   sans state, CRÉE le montage des archives. Un `moved` déplace une adresse
   dans un state, il ne transporte rien d'un state à un autre.

Faits mesurés le 2026-12-04, Terraform 1.17.2, provider hashicorp/vault 5.14.0,
Vault 1.21.4 :
- Vault tire un nouvel accessor à chaque création de montage : c'est l'identité
  distante du montage, et un montage recréé perd ses secrets ;
- importer un `vault_kv_secret_v2` prévoit TOUJOURS une mise à jour sur place
  (`data_json`, `delete_all_versions` et `disable_read` ne sont pas relus), qui
  réécrit le secret en version 2. La version ne sert donc pas de témoin ; le
  contenu, si ;
- un montage déclaré sans import fait planifier une création, que Vault refuse
  à l'apply : `path is already in use`.

La préparation (`setup.yaml`) retient dans `$LAB_STATE_DIR/lab.json` les deux
accessors, le texte réel de la politique et le contenu des deux secrets. Au
départ, les six contrôles échouent.
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from conftest import (
    EtapeEnEchec,
    exiger_workdir,
    message,
    show_json,
    terraform,
    workdir_lab,
)

pytestmark = pytest.mark.no_replay

WORKDIR = workdir_lab(__file__)
LAB_ID = "state-import-moved-drift"
VAULT_ADDR = "http://127.0.0.1:8200"
VAULT_TOKEN = "root"  # noqa: S105 - jeton du Vault de dev du lab, pas un secret
PAIE = "module.paie.vault_mount.this"
ARCHIVES = "module.archives.vault_mount.this"
ARCHIVES_RACINE = "vault_mount.archives"


# ── Vault ────────────────────────────────────────────────────────────────────

def _vault(chemin: str) -> dict:
    req = urllib.request.Request(f"{VAULT_ADDR}/v1/{chemin}",
                                 headers={"X-Vault-Token": VAULT_TOKEN})
    with urllib.request.urlopen(req, timeout=5) as reponse:
        return json.loads(reponse.read())


def _vault_ou_rien(chemin: str) -> dict | None:
    try:
        return _vault(chemin)
    except urllib.error.HTTPError as erreur:
        if erreur.code == 404:
            return None
        raise


def _accessor(montage: str) -> str | None:
    entree = _vault("sys/mounts").get(f"{montage}/")
    return entree["accessor"] if entree else None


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


@pytest.fixture(scope="module")
def gerees(terrain: dict | EtapeEnEchec) -> dict[str, dict] | EtapeEnEchec:
    """Les ressources du state, toutes profondeurs de module, par adresse."""
    if isinstance(terrain, EtapeEnEchec):
        return terrain
    proc = terraform("show", "-json", cwd=WORKDIR)
    if proc.returncode != 0:
        return EtapeEnEchec(message(
            en=f"`terraform show -json` fails in challenge/work: {proc.stderr.strip()[-400:]}",
            fr=f"`terraform show -json` échoue dans challenge/work : {proc.stderr.strip()[-400:]}",
        ))
    racine = (show_json(WORKDIR).get("values") or {}).get("root_module") or {}
    trouvees: dict[str, dict] = {}

    def parcourir(module: dict) -> None:
        for ressource in module.get("resources", []):
            if ressource.get("mode") == "managed":
                trouvees[ressource["address"]] = ressource
        for enfant in module.get("child_modules", []):
            parcourir(enfant)

    parcourir(racine)
    return trouvees


def _par_type(gerees: dict[str, dict], type_: str, cle: str, valeur: str) -> list[str]:
    return [adresse for adresse, r in gerees.items()
            if r.get("type") == type_ and (r.get("values") or {}).get(cle) == valeur]


# --------------------------------------------------------------------------
# 1. Le montage de la paie est adopté dans le module, sans être recréé.
# --------------------------------------------------------------------------
def test_le_montage_paie_est_adopte_dans_le_module(terrain: dict, gerees: dict) -> None:
    actuel = _accessor("paie")
    assert actuel == terrain["accessor_paie"], message(
        en=f"The `paie` mount no longer has its original accessor ({terrain['accessor_paie']}, "
        f"now {actuel}): it was deleted or recreated, and the secrets it held went with it. "
        "Restart with `dsoxlab reset`, and read the plan before applying: an adopted "
        "object shows `will be imported`, never `will be created`.",
        fr=f"Le montage `paie` n'a plus son accessor d'origine ({terrain['accessor_paie']}, "
        f"maintenant {actuel}) : il a été supprimé ou recréé, et les secrets qu'il portait "
        "avec lui. Repartez par `dsoxlab reset`, et lisez le plan avant d'appliquer : un objet "
        "adopté affiche `will be imported`, jamais `will be created`.",
    )
    assert PAIE in gerees, message(
        en=f"`{PAIE}` is not in the state. The `paie` mount must be adopted at the "
        f"module address (an import block whose `to` is `{PAIE}`), then applied. "
        f"Mounts managed now: {_par_type(gerees, 'vault_mount', 'path', 'paie') or 'none'}.",
        fr=f"`{PAIE}` n'est pas dans le state. Le montage `paie` doit être adopté à "
        f"l'adresse du module (un bloc import dont le `to` vaut `{PAIE}`), puis appliqué. "
        f"Montages `paie` gérés aujourd'hui : "
        f"{_par_type(gerees, 'vault_mount', 'path', 'paie') or 'aucun'}.",
    )
    dans_le_state = gerees[PAIE]["values"].get("accessor")
    assert dans_le_state == terrain["accessor_paie"], message(
        en=f"`{PAIE}` points to a mount whose accessor is {dans_le_state}, not the "
        f"original one ({terrain['accessor_paie']}).",
        fr=f"`{PAIE}` désigne un montage d'accessor {dans_le_state}, pas celui "
        f"d'origine ({terrain['accessor_paie']}).",
    )


# --------------------------------------------------------------------------
# 2. Le secret de la paie est géré, contenu intact.
# --------------------------------------------------------------------------
def test_le_secret_de_la_paie_est_gere_et_intact(terrain: dict, gerees: dict) -> None:
    adresses = _par_type(gerees, "vault_kv_secret_v2", "path", "paie/data/config")
    assert adresses, message(
        en="No `vault_kv_secret_v2` of the state manages `paie/data/config`. Adopt it "
        "with an import block (`id = \"paie/data/config\"`); `-generate-config-out` "
        "writes a first draft, which you complete.",
        fr="Aucun `vault_kv_secret_v2` du state ne gère `paie/data/config`. Adoptez-le "
        "par un bloc import (`id = \"paie/data/config\"`) ; `-generate-config-out` en "
        "écrit un premier jet, à compléter.",
    )
    reponse = _vault_ou_rien("paie/data/config")
    donnees = (((reponse or {}).get("data") or {}).get("data")) or {}
    assert donnees == terrain["donnees_paie"], message(
        en=f"`paie/config` no longer holds what it held before adoption: "
        f"{sorted(donnees)} instead of {sorted(terrain['donnees_paie'])}, or different "
        "values. Importing this secret rewrites it with the `data_json` of your code: "
        "it must carry the current values, read in Vault before the apply.",
        fr=f"`paie/config` ne porte plus ce qu'il portait avant l'adoption : "
        f"{sorted(donnees)} au lieu de {sorted(terrain['donnees_paie'])}, ou d'autres "
        "valeurs. Importer ce secret le réécrit avec le `data_json` de votre code : il "
        "doit porter les valeurs actuelles, lues dans Vault avant l'apply.",
    )


# --------------------------------------------------------------------------
# 3. La politique est gérée et garde son texte réel.
# --------------------------------------------------------------------------
def test_la_politique_garde_son_texte_reel(terrain: dict, gerees: dict) -> None:
    adresses = _par_type(gerees, "vault_policy", "name", "paie-lecture")
    assert adresses, message(
        en="The `paie-lecture` policy is not in the state. It exists in Vault: it is "
        "adopted with an import block (`id = \"paie-lecture\"`), not created.",
        fr="La politique `paie-lecture` n'est pas dans le state. Elle existe dans "
        "Vault : elle s'adopte par un bloc import (`id = \"paie-lecture\"`), elle ne "
        "se crée pas.",
    )
    reponse = _vault_ou_rien("sys/policies/acl/paie-lecture")
    texte = ((reponse or {}).get("data") or {}).get("policy", "")
    assert texte == terrain["politique"], message(
        en="The `paie-lecture` policy in Vault no longer has its real text: the "
        "documented version was applied over it. The real text is the one Vault held; "
        "the plan of the import showed it as a change to undo. Reconcile by aligning "
        "`politiques/paie-lecture.hcl` on Vault. Restart with `dsoxlab reset`.",
        fr="La politique `paie-lecture` n'a plus son texte réel dans Vault : la version "
        "documentée a été appliquée par-dessus. Le texte réel est celui que Vault "
        "portait ; le plan de l'import le montrait comme un changement à défaire. "
        "Réconciliez en alignant `politiques/paie-lecture.hcl` sur Vault. Repartez par "
        "`dsoxlab reset`.",
    )


# --------------------------------------------------------------------------
# 4. Les archives ont changé d'adresse sans être recréées.
# --------------------------------------------------------------------------
def test_les_archives_changent_d_adresse_sans_etre_recreees(terrain: dict, gerees: dict) -> None:
    actuel = _accessor("archives")
    rapport = _vault_ou_rien("archives/data/rapport-2025")
    assert actuel == terrain["accessor_archives"] and rapport, message(
        en=f"The `archives` mount was recreated (accessor {actuel} instead of "
        f"{terrain['accessor_archives']}) and the `rapport-2025` report it held is "
        f"{'still there' if rapport else 'gone'}. Without a `moved` block, a new "
        "address means destroy then create. Restart with `dsoxlab reset`.",
        fr=f"Le montage `archives` a été recréé (accessor {actuel} au lieu de "
        f"{terrain['accessor_archives']}) et le rapport `rapport-2025` qu'il portait "
        f"{'est encore là' if rapport else 'a disparu'}. Sans bloc `moved`, une nouvelle "
        "adresse veut dire détruire puis créer. Repartez par `dsoxlab reset`.",
    )
    assert ARCHIVES_RACINE not in gerees and ARCHIVES in gerees, message(
        en=f"The archives mount must be managed at `{ARCHIVES}` and no longer at "
        f"`{ARCHIVES_RACINE}`. Managed now: "
        f"{_par_type(gerees, 'vault_mount', 'path', 'archives') or 'none'}.",
        fr=f"Le montage des archives doit être géré à `{ARCHIVES}`, et plus à "
        f"`{ARCHIVES_RACINE}`. Géré aujourd'hui à : "
        f"{_par_type(gerees, 'vault_mount', 'path', 'archives') or 'aucune adresse'}.",
    )
    assert gerees[ARCHIVES]["values"].get("accessor") == terrain["accessor_archives"], message(
        en=f"`{ARCHIVES}` points to another mount than the original one.",
        fr=f"`{ARCHIVES}` désigne un autre montage que celui d'origine.",
    )


# --------------------------------------------------------------------------
# 5. Plus aucun changement en attente.
# --------------------------------------------------------------------------
def test_plus_aucun_changement_en_attente(terrain: dict, gerees: dict) -> None:
    with tempfile.TemporaryDirectory() as dossier:
        plan = Path(dossier) / "verif.tfplan"
        proc = terraform("plan", "-input=false", "-no-color", "-lock=false",
                         "-detailed-exitcode", f"-out={plan}", cwd=WORKDIR)
        if proc.returncode == 1:
            pytest.fail(message(
                en=f"`terraform plan` fails: {proc.stderr.strip()[-500:]}",
                fr=f"`terraform plan` échoue : {proc.stderr.strip()[-500:]}",
            ))
        changements: list[str] = []
        if proc.returncode == 2:
            vue = terraform("show", "-json", str(plan), cwd=WORKDIR)
            for rc in json.loads(vue.stdout).get("resource_changes", []):
                actions = rc["change"]["actions"]
                if actions != ["no-op"] or rc["change"].get("importing"):
                    etiquette = "import" if rc["change"].get("importing") else "+".join(actions)
                    changements.append(f"{rc['address']} ({etiquette})")
    assert proc.returncode == 0, message(
        en="A plan still announces changes: " + (", ".join(changements) or "see "
        "`terraform plan`") + ". Every adoption must be applied, and the code must "
        "describe the objects as they are, so that the plan says `No changes`.",
        fr="Un plan annonce encore des changements : " + (", ".join(changements) or "voir "
        "`terraform plan`") + ". Chaque adoption doit être appliquée, et le code doit "
        "décrire les objets tels qu'ils sont, pour que le plan dise `No changes`.",
    )


# --------------------------------------------------------------------------
# 6. Un moved ne traverse pas les states.
# --------------------------------------------------------------------------
def test_un_moved_ne_traverse_pas_les_states(terrain: dict, gerees: dict) -> None:
    """Contrôle de comportement, joué dans une copie SANS state.

    La configuration de l'apprenant, avec son bloc `moved`, est planifiée dans un
    dossier vide de state : Terraform n'a aucune adresse d'origine à déplacer et
    planifie une création. Le travail de l'apprenant n'est pas touché.
    """
    with tempfile.TemporaryDirectory() as dossier:
        copie = Path(dossier)
        for element in WORKDIR.iterdir():
            if element.name.startswith("terraform.tfstate") or element.suffix == ".tfplan":
                continue
            if element.is_dir():
                shutil.copytree(element, copie / element.name)
            else:
                shutil.copy2(element, copie / element.name)
        plan = copie / "copie.tfplan"
        proc = terraform("plan", "-input=false", "-no-color", "-lock=false",
                         f"-out={plan}", cwd=copie)
        if proc.returncode != 0:
            pytest.fail(message(
                en=f"The plan of the copy without state fails: {proc.stderr.strip()[-500:]}",
                fr=f"Le plan de la copie sans state échoue : {proc.stderr.strip()[-500:]}",
            ))
        vue = json.loads(terraform("show", "-json", str(plan), cwd=copie).stdout)
    actions = {rc["address"]: rc["change"]["actions"]
               for rc in vue.get("resource_changes", [])}
    assert actions.get(ARCHIVES) == ["create"], message(
        en=f"In a folder without state, the configuration should plan to CREATE "
        f"`{ARCHIVES}` (found: {actions.get(ARCHIVES, 'absent')}). The archives "
        "mount must be called through the `archives` module of `./modules/coffre`.",
        fr=f"Dans un dossier sans state, la configuration devrait planifier la "
        f"CRÉATION de `{ARCHIVES}` (trouvé : {actions.get(ARCHIVES, 'absent')}). Le "
        "montage des archives doit être appelé par le module `archives` de "
        "`./modules/coffre`.",
    )
