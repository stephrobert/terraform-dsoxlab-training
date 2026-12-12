"""Tests fonctionnels du lab « reprendre un apply partiellement échoué ».

La préparation lance un déploiement qui s'arrête en cours de route : le montage
`commandes` et sa configuration sont créés, le montage `journal`, déjà posé à la
main par l'exploitation, fait échouer la création, et la politique qui dépend
des deux montages n'est jamais créée. Un plan enregistré avant le déploiement
reste dans le dossier.

Aucun test n'ouvre les `.tf` de l'apprenant. Tout se lit dans Vault, dans le
state (`terraform show -json` et le fichier `terraform.tfstate`) et dans un plan
rejoué par le correcteur.

La préparation retient dans `$LAB_STATE_DIR/lab.json` l'accessor de chaque
montage (Vault en tire un neuf à chaque création : c'est le témoin qu'un objet
n'a pas été recréé), le lineage et le serial du state après l'échec, et le
secret de l'équipe RH.

Versions mesurées : Terraform 1.17.3, hashicorp/vault 5.14.0, Vault 1.21.
"""

from __future__ import annotations

import json
import os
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
LAB_ID = "state-partial-apply-recovery"
VAULT_ADDR = "http://127.0.0.1:8200"
VAULT_TOKEN = "root"  # noqa: S105 - jeton du Vault de dev du lab, pas un secret
JOURNAL = "vault_mount.journal"
POLITIQUE = "commandes-ecriture"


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
    """Les ressources du state, par adresse."""
    if isinstance(terrain, EtapeEnEchec):
        return terrain
    proc = terraform("show", "-json", cwd=WORKDIR)
    if proc.returncode != 0:
        return EtapeEnEchec(message(
            en=f"`terraform show -json` fails in challenge/work: {proc.stderr.strip()[-400:]}",
            fr=f"`terraform show -json` échoue dans challenge/work : {proc.stderr.strip()[-400:]}",
        ))
    racine = (show_json(WORKDIR).get("values") or {}).get("root_module") or {}
    return {r["address"]: r for r in racine.get("resources", []) if r.get("mode") == "managed"}


def _changement_applique(terrain: dict) -> None:
    """Préalable des tests de préservation : un changement a été appliqué.

    Sans lui, « rien n'a été recréé » serait vrai dès le départ, avant tout
    travail : un test vert sur l'état initial ne mesure rien.
    """
    fichier = WORKDIR / "terraform.tfstate"
    serial = json.loads(fichier.read_text()).get("serial", 0) if fichier.is_file() else 0
    assert serial > terrain["serial"], message(
        en="No change has been applied since the failure: the state is as the "
        "failed deployment left it.",
        fr="Aucun changement n'a été appliqué depuis l'échec : le state est tel que "
        "le déploiement arrêté l'a laissé.",
    )


# --------------------------------------------------------------------------
# 1. Le montage créé avant l'échec est toujours celui d'origine.
# --------------------------------------------------------------------------
def test_le_montage_des_commandes_n_est_pas_recree(terrain: dict) -> None:
    _changement_applique(terrain)
    actuel = _accessor("commandes")
    assert actuel == terrain["accessor_commandes"], message(
        en=f"The `commandes` mount no longer has its original accessor "
        f"({terrain['accessor_commandes']}, now {actuel or 'no mount'}): it was "
        "deleted or recreated.",
        fr=f"Le montage `commandes` n'a plus son accessor d'origine "
        f"({terrain['accessor_commandes']}, maintenant {actuel or 'aucun montage'}) : il "
        "a été supprimé ou recréé.",
    )


# --------------------------------------------------------------------------
# 2. Le montage qui avait fait échouer l'apply est géré, et c'est l'original.
# --------------------------------------------------------------------------
def test_le_journal_est_gere_sans_etre_recree(terrain: dict, gerees: dict) -> None:
    actuel = _accessor("journal")
    assert actuel == terrain["accessor_journal"], message(
        en=f"The `journal` mount no longer has its original accessor "
        f"({terrain['accessor_journal']}, now {actuel or 'no mount'}): the mount set "
        "up by operations was deleted or recreated.",
        fr=f"Le montage `journal` n'a plus son accessor d'origine "
        f"({terrain['accessor_journal']}, maintenant {actuel or 'aucun montage'}) : le "
        "montage posé par l'exploitation a été supprimé ou recréé.",
    )
    assert JOURNAL in gerees, message(
        en=f"`{JOURNAL}` is not in the state: the `journal` mount exists in Vault, but "
        "Terraform does not manage it.",
        fr=f"`{JOURNAL}` n'est pas dans le state : le montage `journal` existe dans "
        "Vault, mais Terraform ne le gère pas.",
    )
    dans_le_state = gerees[JOURNAL]["values"].get("accessor")
    assert dans_le_state == terrain["accessor_journal"], message(
        en=f"`{JOURNAL}` points to a mount whose accessor is {dans_le_state}, not the "
        "original one.",
        fr=f"`{JOURNAL}` désigne un montage d'accessor {dans_le_state}, pas celui "
        "d'origine.",
    )


# --------------------------------------------------------------------------
# 3. Le state est celui d'origine, et il a avancé.
# --------------------------------------------------------------------------
def test_le_state_garde_son_lineage_et_avance(terrain: dict) -> None:
    fichier = WORKDIR / "terraform.tfstate"
    assert fichier.is_file(), message(
        en="challenge/work/terraform.tfstate has disappeared.",
        fr="challenge/work/terraform.tfstate a disparu.",
    )
    etat = json.loads(fichier.read_text())
    assert etat.get("lineage") == terrain["lineage"], message(
        en=f"The state no longer has its original lineage ({terrain['lineage']}, now "
        f"{etat.get('lineage')}): it was replaced by a new state.",
        fr=f"Le state n'a plus son lineage d'origine ({terrain['lineage']}, maintenant "
        f"{etat.get('lineage')}) : il a été remplacé par un state neuf.",
    )
    assert etat.get("serial", 0) > terrain["serial"], message(
        en=f"The serial of the state is {etat.get('serial')}, as after the failure "
        f"({terrain['serial']}): no change has been applied since.",
        fr=f"Le serial du state vaut {etat.get('serial')}, comme après l'échec "
        f"({terrain['serial']}) : aucun changement n'a été appliqué depuis.",
    )


# --------------------------------------------------------------------------
# 4. Les objets de l'autre équipe sont intacts.
# --------------------------------------------------------------------------
def test_les_objets_de_l_equipe_rh_sont_intacts(terrain: dict) -> None:
    _changement_applique(terrain)
    actuel = _accessor("rh")
    assert actuel == terrain["accessor_rh"], message(
        en=f"The `rh` mount of the other team no longer has its original accessor "
        f"({terrain['accessor_rh']}, now {actuel or 'no mount'}).",
        fr=f"Le montage `rh` de l'autre équipe n'a plus son accessor d'origine "
        f"({terrain['accessor_rh']}, maintenant {actuel or 'aucun montage'}).",
    )
    reponse = _vault_ou_rien("rh/data/paie")
    donnees = (((reponse or {}).get("data") or {}).get("data")) or {}
    assert donnees == terrain["donnees_rh"], message(
        en=f"The secret `rh/paie` of the other team has changed: {donnees or 'gone'}.",
        fr=f"Le secret `rh/paie` de l'autre équipe a changé : {donnees or 'disparu'}.",
    )


# --------------------------------------------------------------------------
# 5. Un plan rejoué par le correcteur ne propose plus rien.
# --------------------------------------------------------------------------
def test_un_nouveau_plan_ne_propose_aucun_changement(terrain: dict) -> None:
    proc = terraform("plan", "-detailed-exitcode", "-input=false", "-lock=false",
                     "-no-color", cwd=WORKDIR)
    assert proc.returncode == 0, message(
        en=f"A new plan still proposes changes (exit code {proc.returncode}): the "
        "change is not finished.\n" + (proc.stdout + proc.stderr).strip()[-600:],
        fr=f"Un nouveau plan propose encore des changements (code {proc.returncode}) : "
        "le changement n'est pas terminé.\n" + (proc.stdout + proc.stderr).strip()[-600:],
    )


# --------------------------------------------------------------------------
# 6. La politique que le déploiement n'avait pas créée existe, gérée.
# --------------------------------------------------------------------------
def test_la_politique_existe_et_est_geree(terrain: dict, gerees: dict) -> None:
    reponse = _vault_ou_rien(f"sys/policies/acl/{POLITIQUE}")
    texte = (((reponse or {}).get("data") or {}).get("policy")) or ""
    assert texte, message(
        en=f"The `{POLITIQUE}` policy does not exist in Vault.",
        fr=f"La politique `{POLITIQUE}` n'existe pas dans Vault.",
    )
    assert "commandes/data/*" in texte and "journal/data/*" in texte, message(
        en=f"The `{POLITIQUE}` policy does not cover both mounts:\n{texte}",
        fr=f"La politique `{POLITIQUE}` ne couvre pas les deux montages :\n{texte}",
    )
    gerees_politiques = [a for a, r in gerees.items()
                         if r.get("type") == "vault_policy"
                         and (r.get("values") or {}).get("name") == POLITIQUE]
    assert gerees_politiques, message(
        en=f"The `{POLITIQUE}` policy exists in Vault, but the state does not manage it.",
        fr=f"La politique `{POLITIQUE}` existe dans Vault, mais le state ne la gère pas.",
    )
