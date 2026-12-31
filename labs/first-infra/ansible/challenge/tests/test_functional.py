"""Tests fonctionnels du lab « Terraform appelle Ansible pour de vrai ».

Terraform crée une VM, déclare dans son state l'hôte et le groupe qu'Ansible doit
connaître, puis un playbook joué sur cette VM la configure. Le lab prouve la
chaîne entière sur une VRAIE machine : rien n'est simulé.

Aucun test ne relit les `.tf` ni le playbook de l'apprenant. Tout se lit dans
l'état structuré (`terraform show -json`), dans l'inventaire que le plugin
produit (`ansible-inventory --list`) et sur la VM elle-même (SSH, HTTP).

Versions MESURÉES le 2026-12-31 avant d'écrire une assertion : Terraform 1.17.3,
dmacvicar/libvirt 0.9.9, ansible/ansible 1.5.2, ansible-core 2.21.7,
cloud.terraform 5.0.0. La 4.0.0 de la collection appelle
`get_bin_path(..., required=True)`, que la 2.21 a retiré : son plugin d'inventaire
y échoue. `_exiger_outils` exige donc la 5.0.0 avant de lancer quoi que ce soit.

## Comment on prouve que la VM a démarré

L'état `running` ne prouve rien : une machine sans disque bootable l'est aussi.
La preuve est une connexion SSH avec la clé du lab, qui ne réussit que si le
système a démarré ET que cloud-init a posé la clé et l'adresse.

## Pourquoi un service systemd et non un paquet

Le playbook de référence n'installe aucun paquet : il pose un fichier, un
service et une page. Un `apt` coûterait deux minutes de réseau à chaque
validation et la rendrait dépendante des miroirs, sans rien prouver de plus sur
le geste enseigné (Ansible agit sur la VM que Terraform a créée).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest

from conftest import EtapeEnEchec, exiger_workdir, message, workdir_lab

WORKDIR = workdir_lab(__file__)
LAB_ID = "first-infra-ansible"

URI = "qemu:///system"
POOL = "default"
NOM_DE_LA_VM = "vitrine"
ADRESSE = "192.168.122.233"
UTILISATEUR = "operateur"
GROUPE = "pages"
SERVICE = "vitrine-page"
PORT = 8080
CLE = "cle_lab"
# `/var/tmp` : lisible par qemu, qui tourne sous un autre utilisateur, et pas
# vidé au redémarrage comme `/tmp` (voir le lab first-infra-vm-libvirt).
IMAGE_DE_BASE = "/var/tmp/dsoxlab-images/noble-server-cloudimg-amd64.img"  # noqa: S108

ATTENTE_SSH = 150
COLLECTION_MINIMUM = (5, 0, 0)


def _tf(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["terraform", *args], cwd=cwd or WORKDIR, capture_output=True, text=True,
        check=False,
    )


def _virsh(*args: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["virsh", "-c", URI, *args], capture_output=True, text=True, check=False
        )
    except FileNotFoundError:
        return subprocess.CompletedProcess(
            ["virsh", *args], 127, "", "virsh: command not found / commande introuvable"
        )


def _env_ansible() -> dict[str, str]:
    return {
        **os.environ,
        "ANSIBLE_NOCOLOR": "1",
        "ANSIBLE_FORCE_COLOR": "0",
        "ANSIBLE_HOST_KEY_CHECKING": "False",
        "ANSIBLE_DEPRECATION_WARNINGS": "False",
        "ANSIBLE_INTERPRETER_PYTHON": "auto_silent",
        "ANSIBLE_RETRY_FILES_ENABLED": "False",
    }


def _ansible(*commande: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(commande), cwd=WORKDIR, capture_output=True, text=True, check=False,
        env=_env_ansible(), timeout=600,
    )


def _ssh(*commande: str, delai: int = 5) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            "ssh", "-i", str(WORKDIR / CLE), "-o", "BatchMode=yes",
            "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
            "-o", f"ConnectTimeout={delai}", f"{UTILISATEUR}@{ADRESSE}", *commande,
        ],
        capture_output=True, text=True, check=False, timeout=delai + 30,
    )


def _echec_de_prerequis(explication: str) -> None:
    """Skippe pour l'apprenant, échoue quand un appelant a matérialisé le lab."""
    if os.environ.get("LAB_WORKDIR"):
        raise EtapeEnEchec(explication)
    pytest.skip(explication)


def _exiger_outils() -> None:
    manques: list[str] = []
    if _virsh("pool-info", POOL).returncode != 0:
        manques.append(f"libvirt `{URI}` ou le pool `{POOL}` n'est pas utilisable")
    if _virsh("net-info", "default").returncode != 0:
        manques.append("le réseau libvirt `default` n'est pas défini")
    if not Path(IMAGE_DE_BASE).is_file():
        manques.append(
            f"l'image cloud `{IMAGE_DE_BASE}` est absente (voir le cours du lab)"
        )
    for binaire in ("terraform", "ssh", "ssh-keygen", "ansible", "ansible-playbook",
                    "ansible-inventory", "ansible-galaxy"):
        if shutil.which(binaire) is None:
            manques.append(f"`{binaire}` est absent du PATH")

    if shutil.which("ansible-galaxy"):
        collections = subprocess.run(
            ["ansible-galaxy", "collection", "list", "cloud.terraform", "--format", "json"],
            capture_output=True, text=True, check=False,
        )
        versions: list[tuple[int, ...]] = []
        try:
            for chemin in json.loads(collections.stdout or "{}").values():
                version = chemin.get("cloud.terraform", {}).get("version", "")
                if re.fullmatch(r"\d+\.\d+\.\d+", version):
                    versions.append(tuple(int(n) for n in version.split(".")))
        except (json.JSONDecodeError, AttributeError):
            versions = []
        if not versions:
            manques.append(
                "la collection `cloud.terraform` n'est pas installée "
                "(depuis Git au commit de la 5.0.0, voir le cours du lab)"
            )
        elif versions[0] < COLLECTION_MINIMUM:
            manques.append(
                f"`cloud.terraform` {'.'.join(map(str, versions[0]))} : son plugin "
                "d'inventaire échoue avec ansible-core 2.21 ou plus, installez la "
                "5.0.0 depuis Git (voir le cours du lab)"
            )
    if not manques:
        return
    _echec_de_prerequis(message(
        en="This lab provisions a REAL virtual machine and runs Ansible on it. "
        "Something is missing:\n  - " + "\n  - ".join(manques),
        fr="Ce lab provisionne une VRAIE machine virtuelle et y joue Ansible. Il "
        "manque de quoi le faire :\n  - " + "\n  - ".join(manques),
    ))


def _attendre_ssh() -> bool:
    fin = time.monotonic() + ATTENTE_SSH
    while time.monotonic() < fin:
        reponse = _ssh("hostname")
        if reponse.returncode == 0 and reponse.stdout.strip() == NOM_DE_LA_VM:
            return True
        time.sleep(3)
    return False


@pytest.fixture(scope="module")
def applique() -> Iterator[object]:
    try:
        exiger_workdir(WORKDIR, LAB_ID)
        _exiger_outils()
        if not (WORKDIR / CLE).is_file() or not (WORKDIR / f"{CLE}.pub").is_file():
            yield EtapeEnEchec(message(
                en=f"The SSH key pair `{CLE}` is missing from the working directory. "
                f"Generate it: ssh-keygen -t ed25519 -N '' -f {CLE}",
                fr=f"La paire de clés SSH `{CLE}` est absente du répertoire de travail. "
                f"Génère-la : ssh-keygen -t ed25519 -N '' -f {CLE}",
            ))
            return

        init = _tf("init", "-input=false", "-no-color")
        if init.returncode != 0:
            yield EtapeEnEchec(message(
                en=f"`terraform init` failed.\n{init.stderr[-1500:]}",
                fr=f"`terraform init` a échoué.\n{init.stderr[-1500:]}",
            ))
            return

        app = _tf("apply", "-auto-approve", "-input=false", "-no-color")
        if app.returncode != 0:
            yield EtapeEnEchec(message(
                en="`terraform apply` failed. Are there leftover `???`?\n"
                f"{(app.stderr or app.stdout)[-1800:]}",
                fr="`terraform apply` a échoué. Des `???` subsistent-ils ?\n"
                f"{(app.stderr or app.stdout)[-1800:]}",
            ))
            return
        try:
            yield
        finally:
            # Une VM laissée derrière soi occupe de la mémoire et du disque.
            _tf("destroy", "-auto-approve", "-input=false", "-no-color")
    except EtapeEnEchec as echec:
        yield echec
        return


@pytest.fixture(scope="module")
def vm_prete(applique: object) -> object:
    """La VM répond en SSH : le système a démarré et cloud-init a fini."""
    if isinstance(applique, EtapeEnEchec):
        return applique
    if not _attendre_ssh():
        return EtapeEnEchec(message(
            en=f"The VM `{NOM_DE_LA_VM}` does not answer over SSH at {ADRESSE} "
            f"after {ATTENTE_SSH} s. Is the key `{CLE}` the one cloud-init authorises, "
            "and the address the one network-config sets?",
            fr=f"La VM `{NOM_DE_LA_VM}` ne répond pas en SSH sur {ADRESSE} après "
            f"{ATTENTE_SSH} s. La clé `{CLE}` est-elle celle que cloud-init autorise, "
            "et l'adresse celle que network-config pose ?",
        ))
    return True


@pytest.fixture(scope="module")
def playbook_joue(vm_prete: object) -> object:
    """Le premier passage du playbook de l'apprenant, sur la VM."""
    if isinstance(vm_prete, EtapeEnEchec):
        return vm_prete
    if not (WORKDIR / "playbook.yml").is_file():
        return EtapeEnEchec(message(
            en="`playbook.yml` is missing from the working directory.",
            fr="`playbook.yml` est absent du répertoire de travail.",
        ))
    return _ansible("ansible-playbook", "-i", "inventory.yml", "playbook.yml")


def _etat() -> dict:
    proc = _tf("show", "-json")
    proc.check_returncode()
    return json.loads(proc.stdout)


def _ressources(type_: str) -> list[dict]:
    racine = _etat().get("values", {}).get("root_module", {})
    return [
        r for r in racine.get("resources", [])
        if r["mode"] == "managed" and r["type"] == type_
    ]


def _inventaire() -> dict:
    proc = _ansible("ansible-inventory", "-i", "inventory.yml", "--list")
    assert proc.returncode == 0, message(
        en="`ansible-inventory -i inventory.yml --list` failed:\n"
        f"{(proc.stderr or proc.stdout)[-1500:]}",
        fr="`ansible-inventory -i inventory.yml --list` a échoué :\n"
        f"{(proc.stderr or proc.stdout)[-1500:]}",
    )
    return json.loads(proc.stdout)


def _valeur(brut: object) -> object:
    """Le plugin enveloppe les valeurs du state dans `__ansible_unsafe`."""
    if isinstance(brut, dict) and "__ansible_unsafe" in brut:
        return brut["__ansible_unsafe"]
    return brut


def _recap(sortie: str) -> dict[str, int]:
    trouve = re.search(
        rf"^{NOM_DE_LA_VM}\s*:\s*(?P<champs>ok=.*)$", sortie, flags=re.MULTILINE
    )
    if not trouve:
        return {}
    return {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", trouve["champs"])}


def _page() -> str:
    dernier = ""
    for _ in range(10):
        try:
            with urllib.request.urlopen(f"http://{ADRESSE}:{PORT}/", timeout=5) as rep:
                return rep.read().decode("utf-8", errors="replace")
        except (urllib.error.URLError, OSError) as exc:
            dernier = str(exc)
            time.sleep(2)
    return f"<injoignable : {dernier}>"


# ── 1. La machine ────────────────────────────────────────────────────────────


def test_terraform_a_cree_une_vm_qui_a_demarre(vm_prete: object) -> None:
    """Un domaine géré, en marche, et un système qui répond en SSH."""
    domaines = _ressources("libvirt_domain")
    assert len(domaines) == 1, message(
        en=f"Expected one managed `libvirt_domain` in the state, found {len(domaines)}.",
        fr=f"Un `libvirt_domain` géré était attendu dans le state, {len(domaines)} trouvé(s).",
    )
    assert domaines[0]["values"]["name"] == NOM_DE_LA_VM
    etat = _virsh("domstate", NOM_DE_LA_VM)
    assert etat.stdout.strip() == "running", message(
        en=f"libvirt says the domain is `{etat.stdout.strip() or etat.stderr.strip()}`.",
        fr=f"libvirt dit que le domaine est `{etat.stdout.strip() or etat.stderr.strip()}`.",
    )
    # La connexion SSH est faite par `vm_prete` : elle ne réussit que si
    # cloud-init a posé la clé du lab et l'adresse attendue.
    assert vm_prete is True


# ── 2. L'inventaire dans le state ────────────────────────────────────────────


def test_le_state_declare_le_groupe_et_l_hote(vm_prete: object) -> None:
    """`ansible_group` et `ansible_host` sont des ressources gérées, dont les
    valeurs viennent de la configuration et non d'un fichier posé à côté."""
    groupes = _ressources("ansible_group")
    assert [g["values"]["name"] for g in groupes] == [GROUPE], message(
        en=f"The state must hold exactly one `ansible_group`, named `{GROUPE}`.",
        fr=f"Le state doit porter exactement un `ansible_group`, nommé `{GROUPE}`.",
    )
    hotes = _ressources("ansible_host")
    assert len(hotes) == 1, message(
        en=f"The state must hold one `ansible_host`, found {len(hotes)}.",
        fr=f"Le state doit porter un `ansible_host`, {len(hotes)} trouvé(s).",
    )
    valeurs = hotes[0]["values"]
    assert valeurs["name"] == NOM_DE_LA_VM, message(
        en=f"The host must be named after the VM (`{NOM_DE_LA_VM}`).",
        fr=f"L'hôte doit porter le nom de la VM (`{NOM_DE_LA_VM}`).",
    )
    assert GROUPE in (valeurs.get("groups") or []), message(
        en=f"The host does not belong to the group `{GROUPE}`.",
        fr=f"L'hôte n'appartient pas au groupe `{GROUPE}`.",
    )
    variables = valeurs.get("variables") or {}
    assert variables.get("ansible_host") == ADRESSE, message(
        en=f"`ansible_host` must be the VM address ({ADRESSE}), got "
        f"{variables.get('ansible_host')!r}.",
        fr=f"`ansible_host` doit être l'adresse de la VM ({ADRESSE}), reçu "
        f"{variables.get('ansible_host')!r}.",
    )
    assert variables.get("ansible_user") == UTILISATEUR, message(
        en=f"`ansible_user` must be `{UTILISATEUR}`, the account cloud-init creates.",
        fr=f"`ansible_user` doit être `{UTILISATEUR}`, le compte que cloud-init crée.",
    )
    cle = variables.get("ansible_ssh_private_key_file", "")
    assert Path(cle).is_absolute() and Path(cle).resolve() == (WORKDIR / CLE).resolve(), message(
        en="`ansible_ssh_private_key_file` must be the ABSOLUTE path of the lab key: "
        "Ansible runs from another directory than Terraform's.",
        fr="`ansible_ssh_private_key_file` doit être le chemin ABSOLU de la clé du "
        "lab : Ansible ne s'exécute pas toujours depuis le répertoire de Terraform.",
    )


# ── 3. Le plugin d'inventaire ────────────────────────────────────────────────


def test_le_plugin_d_inventaire_lit_le_state(vm_prete: object) -> None:
    """L'inventaire dynamique, produit par le plugin, contient la VM dans son
    groupe, avec l'adresse déclarée dans le state."""
    inventaire = _inventaire()
    assert NOM_DE_LA_VM in inventaire.get(GROUPE, {}).get("hosts", []), message(
        en=f"`ansible-inventory --list` does not list `{NOM_DE_LA_VM}` in the group `{GROUPE}`.",
        fr=f"`ansible-inventory --list` ne liste pas `{NOM_DE_LA_VM}` dans le groupe `{GROUPE}`.",
    )
    variables = inventaire["_meta"]["hostvars"][NOM_DE_LA_VM]
    assert _valeur(variables.get("ansible_host")) == ADRESSE


# ── 4. Le playbook, sur la VM ────────────────────────────────────────────────


def test_le_playbook_se_joue_sans_echec(playbook_joue: object) -> None:
    assert not isinstance(playbook_joue, str)
    proc = playbook_joue
    assert isinstance(proc, subprocess.CompletedProcess)
    recap = _recap(proc.stdout)
    assert proc.returncode == 0 and recap.get("failed") == 0 and recap.get("unreachable") == 0, message(
        en="`ansible-playbook -i inventory.yml playbook.yml` failed:\n"
        f"{(proc.stdout + proc.stderr)[-1800:]}",
        fr="`ansible-playbook -i inventory.yml playbook.yml` a échoué :\n"
        f"{(proc.stdout + proc.stderr)[-1800:]}",
    )
    assert recap.get("changed", 0) > 0, message(
        en="The playbook changed nothing on a fresh VM: it does not act on the host.",
        fr="Le playbook n'a rien changé sur une VM neuve : il n'agit pas sur l'hôte.",
    )


def test_le_service_tourne_et_demarre_au_boot(playbook_joue: object) -> None:
    """Un état observable SUR la VM, lu depuis la VM, pas un code de sortie."""
    assert isinstance(playbook_joue, subprocess.CompletedProcess)
    actif = _ssh("systemctl", "is-active", SERVICE)
    assert actif.stdout.strip() == "active", message(
        en=f"The service `{SERVICE}` is `{actif.stdout.strip() or actif.stderr.strip()}` on the VM.",
        fr=f"Le service `{SERVICE}` est `{actif.stdout.strip() or actif.stderr.strip()}` sur la VM.",
    )
    active = _ssh("systemctl", "is-enabled", SERVICE)
    assert active.stdout.strip() == "enabled", message(
        en=f"The service `{SERVICE}` is not enabled at boot (it is "
        f"`{active.stdout.strip()}`): it would not survive a reboot.",
        fr=f"Le service `{SERVICE}` n'est pas activé au démarrage (il est "
        f"`{active.stdout.strip()}`) : il ne survivrait pas à un redémarrage.",
    )


def test_la_page_est_servie_et_nomme_l_hote(playbook_joue: object) -> None:
    """La page répond sur le port 8080 et porte le nom de l'hôte tel que
    l'inventaire le nomme : elle est écrite PAR le playbook, pour cet hôte."""
    assert isinstance(playbook_joue, subprocess.CompletedProcess)
    contenu = _page()
    assert NOM_DE_LA_VM in contenu, message(
        en=f"http://{ADRESSE}:{PORT}/ must answer with a page naming the host "
        f"`{NOM_DE_LA_VM}`, got: {contenu[:200]!r}",
        fr=f"http://{ADRESSE}:{PORT}/ doit répondre par une page qui nomme l'hôte "
        f"`{NOM_DE_LA_VM}`, reçu : {contenu[:200]!r}",
    )


def test_le_playbook_est_idempotent(playbook_joue: object) -> None:
    """Un second passage ne change rien : c'est la propriété d'Ansible."""
    assert isinstance(playbook_joue, subprocess.CompletedProcess)
    second = _ansible("ansible-playbook", "-i", "inventory.yml", "playbook.yml")
    recap = _recap(second.stdout)
    assert second.returncode == 0 and recap.get("changed") == 0, message(
        en=f"A second run must change nothing, got changed={recap.get('changed')}:\n"
        f"{second.stdout[-1500:]}",
        fr=f"Un second passage ne doit rien changer, reçu changed={recap.get('changed')} :\n"
        f"{second.stdout[-1500:]}",
    )


# ── 5. Le destroy ────────────────────────────────────────────────────────────


def test_apres_destroy_il_ne_reste_ni_vm_ni_inventaire(playbook_joue: object) -> None:
    """La VM disparaît, et l'inventaire avec elle : il n'y avait rien d'autre à
    nettoyer, parce que tout vivait dans le state."""
    assert isinstance(playbook_joue, subprocess.CompletedProcess)
    detruit = _tf("destroy", "-auto-approve", "-input=false", "-no-color")
    assert detruit.returncode == 0, message(
        en=f"`terraform destroy` failed:\n{(detruit.stderr or detruit.stdout)[-1500:]}",
        fr=f"`terraform destroy` a échoué :\n{(detruit.stderr or detruit.stdout)[-1500:]}",
    )
    restant = _tf("state", "list").stdout.split()
    assert restant == [], message(
        en=f"The state still holds {restant} after the destroy.",
        fr=f"Le state porte encore {restant} après le destroy.",
    )
    assert _virsh("dominfo", NOM_DE_LA_VM).returncode != 0, message(
        en=f"libvirt still knows a domain `{NOM_DE_LA_VM}`.",
        fr=f"libvirt connaît encore un domaine `{NOM_DE_LA_VM}`.",
    )
    inventaire = _ansible("ansible-inventory", "-i", "inventory.yml", "--list")
    hotes = []
    if inventaire.returncode == 0:
        hotes = json.loads(inventaire.stdout).get(GROUPE, {}).get("hosts", [])
    assert NOM_DE_LA_VM not in hotes, message(
        en="The dynamic inventory still lists the VM after the destroy.",
        fr="L'inventaire dynamique liste encore la VM après le destroy.",
    )
