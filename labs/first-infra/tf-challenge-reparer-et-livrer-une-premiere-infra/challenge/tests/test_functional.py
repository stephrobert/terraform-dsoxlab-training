"""test_functional.py : first-infra/tf-challenge-reparer-et-livrer-une-premiere-infra

Challenge du module « Premières infras ». Six contrôles, un par état, lus sur
l'hôte libvirt (`virsh`), dans le state, le plan, le lock file et la VM :

1. le réseau est isolé, actif, et distribue la plage DHCP des entrées ;
2. la VM tourne sur ce réseau, avec la mémoire demandée, réglée par variable ;
3. le provider libvirt est verrouillé sur 0.9.9, et sa contrainte refuse une
   autre série ;
4. un second plan est vide, et rien au préfixe du challenge ne traîne hors du
   state ;
5. le volume de brouillon a disparu, du pool comme du state ;
6. l'inventaire produit par Terraform porte l'adresse réelle de la VM, et le
   playbook y a posé son fichier témoin.

Ce que la préparation (`setup.yaml`) a retenu vit dans
`$LAB_STATE_DIR/challenge.json`, hors du répertoire de travail : préfixe, plage
DHCP, mémoire attendue.

Au départ, l'apply de la collègue a échoué : réseau en NAT, aucune VM,
contrainte `>= 0.8`, brouillon présent, aucun inventaire. Les six échouent.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from conftest import (
    EtapeEnEchec,
    contrainte_admet,
    exiger_workdir,
    message,
    terraform,
    workdir_lab,
)

pytestmark = pytest.mark.no_replay

WORKDIR = workdir_lab(__file__)
LAB_ID = "tf-challenge-reparer-et-livrer-une-premiere-infra"
VIRSH = ["virsh", "-c", "qemu:///system"]
LIBVIRT = "registry.terraform.io/dmacvicar/libvirt"
VERSION_LIBVIRT = "0.9.9"
INVENTAIRE = "inventaire.ini"
CLE = "acces/id_ed25519"
COMPTE = "deploiement"
TEMOIN = "/etc/atelier-temoin"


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

def _virsh(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([*VIRSH, *args], capture_output=True, text=True, timeout=60,
                          check=False)


def _reseau(t: dict) -> str:
    return f"{t['prefixe']}-reseau"


def _domaine(t: dict) -> str:
    return f"{t['prefixe']}-vm"


def _ressources_etat() -> list[dict]:
    proc = terraform("show", "-json", "-no-color", cwd=WORKDIR)
    if proc.returncode != 0:
        return []
    return json.loads(proc.stdout).get("values", {}).get("root_module", {}).get("resources", [])


def _volumes_du_pool(t: dict) -> set[str]:
    lignes = _virsh("vol-list", "default").stdout.splitlines()
    return {ligne.split()[0] for ligne in lignes[2:]
            if ligne.split() and ligne.split()[0].startswith(f"{t['prefixe']}-")}


def _adresse_reelle(t: dict) -> str | None:
    sortie = _virsh("domifaddr", _domaine(t), "--source", "lease").stdout
    trouve = re.search(r"ipv4\s+(\d+\.\d+\.\d+\.\d+)", sortie)
    return trouve.group(1) if trouve else None


def _plan_json() -> dict:
    """Un plan de la configuration, converti en JSON. Lève EtapeEnEchec."""
    with tempfile.TemporaryDirectory() as dossier:
        fichier = Path(dossier) / "controle.tfplan"
        plan = terraform("plan", "-input=false", "-no-color", "-lock=false",
                         f"-out={fichier}", cwd=WORKDIR)
        if plan.returncode != 0:
            raise EtapeEnEchec(message(
                en=f"`terraform plan` fails.\n{plan.stderr[-1500:]}",
                fr=f"`terraform plan` échoue.\n{plan.stderr[-1500:]}",
            ))
        return json.loads(terraform("show", "-json", str(fichier), cwd=WORKDIR).stdout)


# --------------------------------------------------------------------------
# 1. Le réseau est isolé, actif, et distribue la plage DHCP des entrées.
# --------------------------------------------------------------------------
def test_le_reseau_est_isole_et_distribue_la_plage(terrain: dict) -> None:
    nom = _reseau(terrain)
    xml = _virsh("net-dumpxml", nom)
    assert xml.returncode == 0, message(
        en=f"The `{nom}` network does not exist on the libvirt host.",
        fr=f"Le réseau `{nom}` n'existe pas sur l'hôte libvirt.",
    )
    assert re.search(r"Active:\s+yes", _virsh("net-info", nom).stdout), message(
        en=f"The `{nom}` network exists but is not active.",
        fr=f"Le réseau `{nom}` existe mais n'est pas actif.",
    )
    # XML rendu par le libvirt local, pas une donnée venue de l'extérieur.
    racine = ET.fromstring(xml.stdout)  # noqa: S314
    assert racine.find("forward") is None, message(
        en=f"The `{nom}` network forwards traffic out "
        f"(mode `{racine.find('forward').get('mode')}`): the workshop network must be isolated."
        if racine.find("forward") is not None else "",
        fr=f"Le réseau `{nom}` fait sortir le trafic "
        f"(mode `{racine.find('forward').get('mode')}`) : le réseau de l'atelier doit être isolé."
        if racine.find("forward") is not None else "",
    )
    plage = racine.find("./ip/dhcp/range")
    obtenu = (plage.get("start"), plage.get("end")) if plage is not None else None
    attendu = (terrain["dhcp_debut"], terrain["dhcp_fin"])
    assert obtenu == attendu, message(
        en=f"The DHCP range of `{nom}` is {obtenu}, {attendu} expected.",
        fr=f"La plage DHCP de `{nom}` vaut {obtenu}, {attendu} attendu.",
    )


# --------------------------------------------------------------------------
# 2. La VM tourne sur ce réseau, avec la mémoire demandée, réglée par variable.
# --------------------------------------------------------------------------
def test_la_vm_tourne_sur_le_reseau_avec_la_memoire_demandee(terrain: dict) -> None:
    dom = _domaine(terrain)
    etat = _virsh("domstate", dom)
    assert etat.returncode == 0 and etat.stdout.strip() == "running", message(
        en=f"The `{dom}` machine is not running ({(etat.stdout or etat.stderr).strip()}).",
        fr=f"La machine `{dom}` ne tourne pas ({(etat.stdout or etat.stderr).strip()}).",
    )
    # XML rendu par le libvirt local, pas une donnée venue de l'extérieur.
    racine = ET.fromstring(_virsh("dumpxml", dom).stdout)  # noqa: S314
    reseaux = [s.get("network") for s in racine.findall("./devices/interface/source")]
    assert reseaux == [_reseau(terrain)], message(
        en=f"`{dom}` is attached to {reseaux}, only `{_reseau(terrain)}` expected.",
        fr=f"`{dom}` est raccordée à {reseaux}, seulement `{_reseau(terrain)}` attendu.",
    )
    memoire = racine.find("memory")
    kib = int(memoire.text) * {"KiB": 1, "MiB": 1024, "GiB": 1024 * 1024}[memoire.get("unit", "KiB")]
    assert kib == terrain["memoire_mib"] * 1024, message(
        en=f"`{dom}` has {kib // 1024} MiB of memory, {terrain['memoire_mib']} MiB expected.",
        fr=f"`{dom}` a {kib // 1024} Mio de mémoire, {terrain['memoire_mib']} Mio attendus.",
    )
    config = _plan_json()
    domaines = [r for r in config["configuration"]["root_module"].get("resources", [])
                if r["type"] == "libvirt_domain"]
    refs = [ref for r in domaines for ref in
            r.get("expressions", {}).get("memory", {}).get("references", [])]
    assert any(ref.startswith("var.") for ref in refs), message(
        en="The memory of the machine is written in the code: it must come from a "
        "variable, set in a values file.",
        fr="La mémoire de la machine est écrite dans le code : elle doit venir d'une "
        "variable, réglée dans un fichier de valeurs.",
    )


# --------------------------------------------------------------------------
# 3. Le provider est verrouillé sur 0.9.9, et sa contrainte refuse une autre série.
# --------------------------------------------------------------------------
def test_le_provider_est_verrouille_sur_la_serie_0_9() -> None:
    lock = WORKDIR / ".terraform.lock.hcl"
    texte = lock.read_text(encoding="utf-8") if lock.is_file() else ""
    bloc = re.search(r'provider "' + re.escape(LIBVIRT) + r'" \{(.*?)\n\}', texte, re.S)
    assert bloc, message(
        en=f"The lock file does not lock `{LIBVIRT}`.",
        fr=f"Le lock file ne verrouille pas `{LIBVIRT}`.",
    )
    version = re.search(r'\bversion\s*=\s*"([^"]+)"', bloc.group(1))
    assert version and version.group(1) == VERSION_LIBVIRT, message(
        en=f"The lock file holds libvirt {version.group(1) if version else '?'}, "
        f"{VERSION_LIBVIRT} expected.",
        fr=f"Le lock file retient libvirt {version.group(1) if version else '?'}, "
        f"{VERSION_LIBVIRT} attendu.",
    )
    # La contrainte se lit dans la configuration : `init` ne réécrit pas celle
    # du lock tant que 0.9.9 la satisfait (voir `contrainte_admet`, conftest.py).
    contrainte = _plan_json()["configuration"].get("provider_config", {}).get(
        "libvirt", {}).get("version_constraint", "")
    assert contrainte and contrainte_admet(contrainte, VERSION_LIBVIRT), message(
        en=f"The declared constraint `{contrainte}` does not admit {VERSION_LIBVIRT}.",
        fr=f"La contrainte déclarée `{contrainte}` n'admet pas {VERSION_LIBVIRT}.",
    )
    admises = [v for v in ("0.8.1", "0.10.0", "1.0.0") if contrainte_admet(contrainte, v)]
    assert not admises, message(
        en=f"The constraint `{contrainte}` still lets through {admises}: another "
        "series than 0.9 changes the schema of the resources.",
        fr=f"La contrainte `{contrainte}` laisse encore passer {admises} : une autre "
        "série que 0.9 change le schéma des ressources.",
    )


# --------------------------------------------------------------------------
# 4. Un second plan est vide, et rien au préfixe ne traîne hors du state.
# --------------------------------------------------------------------------
def test_un_second_plan_est_vide_et_rien_ne_traine_hors_du_state(terrain: dict) -> None:
    plan = terraform("plan", "-detailed-exitcode", "-input=false", "-no-color",
                     "-lock=false", cwd=WORKDIR)
    assert plan.returncode == 0, message(
        en=f"`terraform plan -detailed-exitcode` returns {plan.returncode}, 0 expected "
        "(1: error, 2: changes pending).\n" + (plan.stderr or plan.stdout)[-1500:],
        fr=f"`terraform plan -detailed-exitcode` rend {plan.returncode}, 0 attendu "
        "(1 : erreur, 2 : changements en attente).\n" + (plan.stderr or plan.stdout)[-1500:],
    )
    ressources = _ressources_etat()
    geres_dom = {r["values"].get("name") for r in ressources if r["type"] == "libvirt_domain"}
    geres_vol = {r["values"].get("name") for r in ressources if r["type"] == "libvirt_volume"}
    hote_dom = {d for d in _virsh("list", "--all", "--name").stdout.split()
                if d.startswith(f"{terrain['prefixe']}-")}
    orphelins = sorted((hote_dom - geres_dom) | (_volumes_du_pool(terrain) - geres_vol))
    assert not orphelins, message(
        en=f"These objects exist on the libvirt host but in no state: {orphelins}. "
        "Terraform no longer manages them, and nothing will ever remove them.",
        fr=f"Ces objets existent sur l'hôte libvirt mais dans aucun state : {orphelins}. "
        "Terraform ne les gère plus, et rien ne les retirera jamais.",
    )


# --------------------------------------------------------------------------
# 5. Le volume de brouillon a disparu, du pool comme du state.
# --------------------------------------------------------------------------
def test_le_volume_de_brouillon_a_disparu(terrain: dict) -> None:
    brouillon = f"{terrain['prefixe']}-brouillon.qcow2"
    assert brouillon not in _volumes_du_pool(terrain), message(
        en=f"`{brouillon}` is still in the `default` pool.",
        fr=f"`{brouillon}` est toujours dans le pool `default`.",
    )
    dans_le_state = [r["address"] for r in _ressources_etat()
                     if r["values"].get("name") == brouillon]
    assert not dans_le_state, message(
        en=f"`{brouillon}` is still in the state, as {dans_le_state}.",
        fr=f"`{brouillon}` est toujours dans le state, sous {dans_le_state}.",
    )
    assert any(r["type"] == "libvirt_domain" for r in _ressources_etat()), message(
        en="The state holds no machine: the configuration has not been applied.",
        fr="Le state ne porte aucune machine : la configuration n'a pas été appliquée.",
    )


# --------------------------------------------------------------------------
# 6. L'inventaire porte l'adresse réelle, et le playbook a posé son témoin.
# --------------------------------------------------------------------------
def test_l_inventaire_porte_l_adresse_reelle_et_le_playbook_a_tourne(terrain: dict) -> None:
    fichier = WORKDIR / INVENTAIRE
    produits = [r for r in _ressources_etat() if r["type"] == "local_file"
                and Path(r["values"].get("filename", "")).name == INVENTAIRE]
    assert fichier.is_file() and produits, message(
        en=f"`{INVENTAIRE}` must be written by Terraform, by a resource of the state.",
        fr=f"`{INVENTAIRE}` doit être écrit par Terraform, par une ressource du state.",
    )
    adresse = _adresse_reelle(terrain)
    assert adresse, message(
        en=f"`{_domaine(terrain)}` has no DHCP lease: it did not get an address.",
        fr=f"`{_domaine(terrain)}` n'a aucun bail DHCP : elle n'a pas reçu d'adresse.",
    )
    assert re.search(r"(?<![\d.])" + re.escape(adresse) + r"(?![\d.])", fichier.read_text()), message(
        en=f"`{INVENTAIRE}` does not hold {adresse}, the address the DHCP gave the machine.",
        fr=f"`{INVENTAIRE}` ne porte pas {adresse}, l'adresse que le DHCP a donnée à la machine.",
    )
    ssh = subprocess.run(
        ["ssh", "-i", str(WORKDIR / CLE), "-o", "BatchMode=yes", "-o", "ConnectTimeout=10",
         "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
         "-o", "LogLevel=ERROR", f"{COMPTE}@{adresse}", "cat", TEMOIN],
        capture_output=True, text=True, timeout=60, check=False,
    )
    assert ssh.returncode == 0 and "configuré par Ansible" in ssh.stdout, message(
        en=f"`{TEMOIN}` is missing on the machine: run the `temoin.yml` playbook "
        f"with the inventory.\n{ssh.stderr[-400:]}",
        fr=f"`{TEMOIN}` est absent de la machine : jouez le playbook `temoin.yml` "
        f"avec l'inventaire.\n{ssh.stderr[-400:]}",
    )
