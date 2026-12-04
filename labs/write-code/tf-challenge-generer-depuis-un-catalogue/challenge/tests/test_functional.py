"""test_functional.py : write-code/tf-challenge-generer-depuis-un-catalogue

Challenge du module « Écrire du code : répéter et contrôler ». Huit contrôles,
un par état, lus dans le state, sur le disque et dans des plans rejoués par le
correcteur :

1. les instances sont indexées par nom de rôle, plus par position ;
2. les identifiants des serveurs relevés à la préparation sont inchangés ;
3. le rôle désactivé n'a plus rien, ni dans le state ni sur le disque ;
4. retirer un rôle du catalogue ne détruit que l'identifiant de ce rôle ;
5. chaque user-data porte une partie cloud-init par paquet, et suit la liste ;
6. un `plan -destroy` refuse de détruire l'identifiant de la flotte ;
7. un nom de paquet invalide fait échouer le plan sur la validation ;
8. le fuseau horaire vient du fichier `commun/fuseau.txt`, pas du code.

La préparation (`setup.yaml`) applique la configuration de départ, écrite avec
`count`, et retient dans `$LAB_STATE_DIR/challenge.json` l'identifiant de
chaque serveur actif. Au départ, les huit contrôles échouent.

Les plans du correcteur passent un autre catalogue par `-var-file` et
`-lock=false` : ils ne modifient ni le state ni les fichiers de l'apprenant.
Le contrôle 8 rejoue le plan dans une copie du répertoire.
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

import pytest

from conftest import EtapeEnEchec, exiger_workdir, message, terraform, workdir_lab

pytestmark = pytest.mark.no_replay

WORKDIR = workdir_lab(__file__)
LAB_ID = "tf-challenge-generer-depuis-un-catalogue"
CATALOGUE = "roles.auto.tfvars.json"
FUSEAU = Path("commun") / "fuseau.txt"
SERVEUR = "random_id.serveur"
USER_DATA = "local_file.user_data"
CLOUDINIT = "data.cloudinit_config.role"
FLOTTE = "random_id.flotte"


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


@pytest.fixture(scope="module")
def roles() -> dict:
    exiger_workdir(WORKDIR, LAB_ID)
    return json.loads((WORKDIR / CATALOGUE).read_text())["roles"]


def _actifs(roles: dict) -> set[str]:
    return {nom for nom, role in roles.items() if role["actif"]}


# ── Lecture de l'état réel ───────────────────────────────────────────────────

def _ressources() -> list[dict]:
    proc = terraform("show", "-json", "-no-color", cwd=WORKDIR)
    if proc.returncode != 0 or not proc.stdout.strip():
        return []
    return json.loads(proc.stdout).get("values", {}).get("root_module", {}).get("resources", [])


def _instances(adresse: str) -> list[dict]:
    """Les instances d'une ressource du state, `adresse` sans index."""
    return [r for r in _ressources() if f"{'data.' if r['mode'] == 'data' else ''}"
            f"{r['type']}.{r['name']}" == adresse]


def _plan(cwd: Path, roles: dict | None = None) -> tuple[int, str, dict]:
    """Un plan du correcteur, sans verrou ni écriture. Rend (code, stderr, plan JSON)."""
    with tempfile.TemporaryDirectory() as dossier:
        args = ["plan", "-input=false", "-no-color", "-lock=false",
                f"-out={dossier}/controle.tfplan"]
        if roles is not None:
            valeurs = Path(dossier) / "catalogue.tfvars.json"
            valeurs.write_text(json.dumps({"roles": roles}), encoding="utf-8")
            args.append(f"-var-file={valeurs}")
        proc = terraform(*args, cwd=cwd)
        if proc.returncode != 0:
            return proc.returncode, proc.stderr, {}
        show = terraform("show", "-json", f"{dossier}/controle.tfplan", cwd=cwd)
        show.check_returncode()
    return 0, "", json.loads(show.stdout)


def _plan_reussi(cwd: Path, roles: dict | None, en: str, fr: str) -> dict:
    code, erreur, plan = _plan(cwd, roles)
    if code != 0:
        raise EtapeEnEchec(message(
            en=f"{en}: `terraform plan` fails.\n{erreur[-1500:]}",
            fr=f"{fr} : `terraform plan` échoue.\n{erreur[-1500:]}",
        ))
    return plan


def _changements(plan: dict) -> dict[str, list[str]]:
    return {c["address"]: c["change"]["actions"] for c in plan.get("resource_changes", [])}


# --------------------------------------------------------------------------
# 1. Les instances sont indexées par nom de rôle.
# --------------------------------------------------------------------------
def test_les_instances_sont_indexees_par_nom(roles: dict) -> None:
    for adresse in (SERVEUR, USER_DATA, CLOUDINIT):
        cles = [r.get("index") for r in _instances(adresse)]
        assert cles and all(isinstance(c, str) for c in cles), message(
            en=f"`{adresse}` is still indexed by position ({cles}). Each instance "
            "must be identified by the name of its role.",
            fr=f"`{adresse}` est encore indexé par position ({cles}). Chaque "
            "instance doit être identifiée par le nom de son rôle.",
        )
        assert set(cles) == _actifs(roles), message(
            en=f"`{adresse}` has the keys {sorted(cles)}, the active roles are "
            f"{sorted(_actifs(roles))}.",
            fr=f"`{adresse}` porte les clés {sorted(cles)}, les rôles actifs sont "
            f"{sorted(_actifs(roles))}.",
        )


# --------------------------------------------------------------------------
# 2. Les identifiants des serveurs n'ont pas changé.
# --------------------------------------------------------------------------
def test_les_identifiants_des_serveurs_sont_inchanges(terrain: dict) -> None:
    trouves = {r.get("index"): r["values"]["hex"] for r in _instances(SERVEUR)}
    for role, identifiant in sorted(terrain["identifiants"].items()):
        assert trouves.get(role) == identifiant, message(
            en=f"The server of role `{role}` had the identifier {identifiant}; "
            f"`{SERVEUR}[\"{role}\"]` now holds {trouves.get(role)!r}. The "
            "migration recreated it instead of moving it.",
            fr=f"Le serveur du rôle `{role}` avait l'identifiant {identifiant} ; "
            f"`{SERVEUR}[\"{role}\"]` porte maintenant {trouves.get(role)!r}. La "
            "migration l'a recréé au lieu de le déplacer.",
        )


# --------------------------------------------------------------------------
# 3. Le rôle désactivé n'a plus rien, ni dans le state ni sur le disque.
# --------------------------------------------------------------------------
def test_les_roles_desactives_sont_absents(roles: dict) -> None:
    inactifs = sorted(set(roles) - _actifs(roles))
    for adresse in (SERVEUR, USER_DATA):
        nombre = len(_instances(adresse))
        assert nombre == len(_actifs(roles)), message(
            en=f"The state holds {nombre} instances of `{adresse}` for "
            f"{len(_actifs(roles))} active roles. A disabled role ({', '.join(inactifs)}) "
            "must not create anything.",
            fr=f"Le state porte {nombre} instances de `{adresse}` pour "
            f"{len(_actifs(roles))} rôles actifs. Un rôle désactivé "
            f"({', '.join(inactifs)}) ne doit rien créer.",
        )
    for role in inactifs:
        fichier = WORKDIR / "user-data" / f"{role}.cfg"
        assert not fichier.exists(), message(
            en=f"`user-data/{role}.cfg` still exists, though role `{role}` is disabled.",
            fr=f"`user-data/{role}.cfg` existe encore, alors que le rôle `{role}` "
            "est désactivé.",
        )


# --------------------------------------------------------------------------
# 4. Retirer un rôle ne détruit que l'identifiant de ce rôle.
# --------------------------------------------------------------------------
def test_retirer_un_role_ne_detruit_que_lui(roles: dict) -> None:
    retire = "cache"
    reste = {nom: role for nom, role in roles.items() if nom != retire}
    plan = _plan_reussi(WORKDIR, reste, f"Without role `{retire}`",
                        f"Sans le rôle `{retire}`")
    detruits = sorted(adresse for adresse, actions in _changements(plan).items()
                      if adresse.startswith(f"{SERVEUR}[") and "delete" in actions)
    voulu = [f'{SERVEUR}["{retire}"]']
    assert detruits == voulu, message(
        en=f"Removing role `{retire}` from the catalogue destroys {detruits}; only "
        f"{voulu} should go. The other servers would lose their identity.",
        fr=f"Retirer le rôle `{retire}` du catalogue détruit {detruits} ; seul "
        f"{voulu} devrait partir. Les autres serveurs perdraient leur identité.",
    )


# --------------------------------------------------------------------------
# 5. Une partie cloud-init par paquet, et le nombre suit la liste.
# --------------------------------------------------------------------------
def _parties_prevues(plan: dict, role: str) -> int | None:
    adresse = f'{CLOUDINIT}["{role}"]'
    for etat in (plan.get("prior_state", {}), plan.get("planned_values", {})):
        for r in etat.get("values", etat).get("root_module", {}).get("resources", []):
            if r.get("address") == adresse:
                return len(r.get("values", {}).get("part") or [])
    apres = _changements_apres(plan).get(f'{USER_DATA}["{role}"]') or {}
    contenu = apres.get("content")
    return contenu.count("Content-Disposition:") if isinstance(contenu, str) else None


def _changements_apres(plan: dict) -> dict[str, dict]:
    return {c["address"]: c["change"].get("after") or {}
            for c in plan.get("resource_changes", [])}


def test_une_partie_par_paquet(roles: dict) -> None:
    parties = {r.get("index"): len(r["values"].get("part") or []) for r in _instances(CLOUDINIT)}
    for role in sorted(_actifs(roles)):
        voulu = 1 + len(roles[role]["paquets"])
        assert parties.get(role) == voulu, message(
            en=f"The user-data of `{role}` has {parties.get(role)} parts; {voulu} "
            "expected: the common part, then one part per package.",
            fr=f"Le user-data de `{role}` a {parties.get(role)} parties ; {voulu} "
            "attendues : la partie commune, puis une partie par paquet.",
        )
    autre = json.loads(json.dumps(roles))
    autre["web"]["paquets"] = [*autre["web"]["paquets"], "fail2ban", "unattended-upgrades"]
    plan = _plan_reussi(WORKDIR, autre, "With two more packages for `web`",
                        "Avec deux paquets de plus pour `web`")
    voulu = 1 + len(autre["web"]["paquets"])
    prevu = _parties_prevues(plan, "web")
    assert prevu == voulu, message(
        en=f"With two more packages for `web`, its user-data would have {prevu} "
        f"parts instead of {voulu}: the parts do not follow the list.",
        fr=f"Avec deux paquets de plus pour `web`, son user-data aurait {prevu} "
        f"parties au lieu de {voulu} : les parties ne suivent pas la liste.",
    )


# --------------------------------------------------------------------------
# 6. L'identifiant de la flotte ne peut pas être détruit.
# --------------------------------------------------------------------------
def test_la_flotte_est_protegee_contre_la_destruction() -> None:
    exiger_workdir(WORKDIR, LAB_ID)
    with tempfile.TemporaryDirectory() as dossier:
        proc = terraform("plan", "-destroy", "-input=false", "-no-color", "-lock=false",
                         f"-out={dossier}/destruction.tfplan", cwd=WORKDIR)
    assert proc.returncode != 0 and FLOTTE in proc.stderr \
        and "prevent_destroy" in proc.stderr, message(
        en=f"`terraform plan -destroy` would destroy `{FLOTTE}`: Terraform must "
        "refuse it.",
        fr=f"`terraform plan -destroy` détruirait `{FLOTTE}` : Terraform doit le "
        "refuser.",
    )


# --------------------------------------------------------------------------
# 7. Un nom de paquet invalide est refusé avant toute création.
# --------------------------------------------------------------------------
def test_un_paquet_invalide_est_refuse(roles: dict) -> None:
    faux = json.loads(json.dumps(roles))
    faux["base"]["paquets"] = [*faux["base"]["paquets"], "Postgresql Client"]
    code, erreur, _ = _plan(WORKDIR, faux)
    assert code != 0 and "Invalid value for variable" in erreur, message(
        en="A catalogue with the package `Postgresql Client` (capital letter, space) "
        "is accepted: the plan should fail on the validation of `roles`.",
        fr="Un catalogue avec le paquet `Postgresql Client` (majuscule, espace) est "
        "accepté : le plan devrait échouer sur la validation de `roles`.",
    )


# --------------------------------------------------------------------------
# 8. Le fuseau horaire vient du fichier commun.
# --------------------------------------------------------------------------
def test_le_fuseau_vient_du_fichier_commun(roles: dict) -> None:
    lus = [r for r in _ressources() if r["mode"] == "data" and r["type"] == "local_file"
           and str(r["values"].get("filename", "")).endswith(str(FUSEAU))]
    assert lus, message(
        en=f"No data source reads `{FUSEAU}` in the state.",
        fr=f"Aucune data source ne lit `{FUSEAU}` dans le state.",
    )
    nouveau = "America/Montreal"
    with tempfile.TemporaryDirectory() as dossier:
        copie = Path(dossier) / "copie"
        shutil.copytree(WORKDIR, copie, symlinks=True,
                        ignore=shutil.ignore_patterns(".terraform"))
        if (WORKDIR / ".terraform").is_dir():
            (copie / ".terraform").symlink_to(WORKDIR / ".terraform")
        (copie / FUSEAU).write_text(f"{nouveau}\n", encoding="utf-8")
        plan = _plan_reussi(copie, None, f"With another time zone in `{FUSEAU}`",
                            f"Avec un autre fuseau dans `{FUSEAU}`")
    apres = _changements_apres(plan)
    for role in sorted(_actifs(roles)):
        contenu = apres.get(f'{USER_DATA}["{role}"]', {}).get("content")
        assert isinstance(contenu, str) and f"timezone: {nouveau}" in contenu, message(
            en=f"With `{nouveau}` in `{FUSEAU}`, the user-data of `{role}` does not "
            "follow: the time zone is written in the code.",
            fr=f"Avec `{nouveau}` dans `{FUSEAU}`, le user-data de `{role}` ne suit "
            "pas : le fuseau est écrit dans le code.",
        )
