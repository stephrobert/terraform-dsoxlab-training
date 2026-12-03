"""test_functional.py : getting-started/install-and-verify-terraform

Six preuves qu'une version exacte de Terraform a été installée par la méthode
binaire, avec ses vérifications, et qu'un cache de providers sert vraiment.

Aucun test ne lit une sortie destinée à un humain pour en tirer un état. Le
binaire installé est interrogé par `terraform version -json`. La signature est
vérifiée par gpg dans un trousseau jetable, sur le fichier `--status-fd`, qui
est la sortie machine de gpg. Le reste est lu sur le disque : empreintes
SHA256, contenu de l'archive, liens de `.terraform/`.

Aucun test n'a besoin du réseau : tout ce qu'il vérifie a été téléchargé par
l'apprenant.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

from conftest import exiger_workdir, message, workdir_lab

WORKDIR = workdir_lab(__file__)
LAB_ID = "getting-started-install-and-verify-terraform"

# Empreinte de la clé primaire de HashiCorp, publiée sur
# https://www.hashicorp.com/security. Relevée le 2026-12-03 sur la clé
# servie par https://www.hashicorp.com/.well-known/pgp-key.txt.
EMPREINTE_HASHICORP = "C874011F0AB405110D02105534365D9472D7468F"

PROVIDER = "registry.terraform.io/hashicorp/random"
VERSION_PROVIDER = "3.9.1"


def _plateforme() -> str:
    machine = platform.machine().lower()
    arch = {"x86_64": "amd64", "amd64": "amd64", "aarch64": "arm64", "arm64": "arm64"}.get(
        machine, machine)
    return f"{platform.system().lower()}_{arch}"


def _version_imposee() -> str:
    fichier = WORKDIR / ".terraform-version"
    assert fichier.is_file(), message(
        en="`.terraform-version` is missing from the working directory: it "
        "is the file that sets the version to install. Restore it with "
        f"`dsoxlab reset {LAB_ID}`.",
        fr="`.terraform-version` manque dans le répertoire de travail : c'est "
        "lui qui fixe la version à installer. Remettez-le avec "
        f"`dsoxlab reset {LAB_ID}`.",
    )
    return fichier.read_text().strip()


def _telechargement(nom: str) -> Path:
    chemin = WORKDIR / "telechargements" / nom
    assert chemin.is_file(), message(
        en=f"`telechargements/{nom}` is missing. Download it from "
        "releases.hashicorp.com, next to the archive.",
        fr=f"`telechargements/{nom}` manque. Téléchargez-le depuis "
        "releases.hashicorp.com, à côté de l'archive.",
    )
    return chemin


def _sha256(donnees: bytes) -> str:
    return hashlib.sha256(donnees).hexdigest()


def _sommes_publiees(version: str) -> dict[str, str]:
    """Le fichier SHA256SUMS, lu comme la table nom -> empreinte qu'il est."""
    sommes = _telechargement(f"terraform_{version}_SHA256SUMS")
    table: dict[str, str] = {}
    for ligne in sommes.read_text().splitlines():
        morceaux = ligne.split()
        if len(morceaux) == 2:
            table[morceaux[1].lstrip("*")] = morceaux[0]
    return table


# --------------------------------------------------------------------------
# 1. Le binaire installé est la version qu'impose le projet.
# --------------------------------------------------------------------------
def test_le_binaire_installe_est_la_version_imposee() -> None:
    exiger_workdir(WORKDIR, LAB_ID)
    attendue = _version_imposee()
    binaire = WORKDIR / "bin" / "terraform"
    assert binaire.is_file() and os.access(binaire, os.X_OK), message(
        en="No executable `bin/terraform` in the working directory. Install "
        "the binary there, with execute permission.",
        fr="Aucun `bin/terraform` exécutable dans le répertoire de travail. "
        "Installez-y le binaire, avec le droit d'exécution.",
    )
    proc = subprocess.run([str(binaire), "version", "-json"], capture_output=True,
                          text=True, check=False, cwd=WORKDIR)
    assert proc.returncode == 0, message(
        en=f"`bin/terraform version -json` fails.\n{proc.stderr[-800:]}",
        fr=f"`bin/terraform version -json` échoue.\n{proc.stderr[-800:]}",
    )
    version = json.loads(proc.stdout).get("terraform_version")
    assert version == attendue, message(
        en=f"`bin/terraform` reports version {version}, but "
        f"`.terraform-version` sets {attendue}.",
        fr=f"`bin/terraform` annonce la version {version}, alors que "
        f"`.terraform-version` impose {attendue}.",
    )


# --------------------------------------------------------------------------
# 2. La liste des sommes est signée par HashiCorp, et par sa clé à lui.
# --------------------------------------------------------------------------
def test_la_liste_des_sommes_est_signee_par_hashicorp() -> None:
    exiger_workdir(WORKDIR, LAB_ID)
    version = _version_imposee()
    cle = _telechargement("hashicorp.asc")
    sommes = _telechargement(f"terraform_{version}_SHA256SUMS")
    signature = _telechargement(f"terraform_{version}_SHA256SUMS.sig")
    gpg = shutil.which("gpg")
    assert gpg, message(
        en="`gpg` is not installed: it is needed to check the signature.",
        fr="`gpg` n'est pas installé : il sert à vérifier la signature.",
    )
    # Un trousseau jetable : le test ne touche jamais celui de l'apprenant.
    with tempfile.TemporaryDirectory() as trousseau:
        os.chmod(trousseau, 0o700)
        env = {**os.environ, "GNUPGHOME": trousseau}
        subprocess.run([gpg, "--batch", "--import", str(cle)], env=env,
                       capture_output=True, check=False)
        proc = subprocess.run(
            [gpg, "--batch", "--status-fd", "1", "--verify", str(signature), str(sommes)],
            env=env, capture_output=True, text=True, check=False,
        )
    valides = [ligne.split() for ligne in proc.stdout.splitlines()
               if ligne.startswith("[GNUPG:] VALIDSIG ")]
    assert valides, message(
        en=f"The signature of `terraform_{version}_SHA256SUMS` does not verify "
        "with the key in `hashicorp.asc`. Either a file was altered, or the "
        "key is not HashiCorp's.",
        fr=f"La signature de `terraform_{version}_SHA256SUMS` ne se vérifie pas "
        "avec la clé de `hashicorp.asc`. Soit un fichier a été modifié, soit "
        "la clé n'est pas celle de HashiCorp.",
    )
    # Le dernier champ de VALIDSIG est l'empreinte de la clé PRIMAIRE : une
    # signature valide d'une autre clé ne prouve rien.
    assert valides[0][-1] == EMPREINTE_HASHICORP, message(
        en=f"The signature is valid, but made by key {valides[0][-1]}, not by "
        f"HashiCorp's ({EMPREINTE_HASHICORP}).",
        fr=f"La signature est valide, mais faite par la clé {valides[0][-1]}, "
        f"pas par celle de HashiCorp ({EMPREINTE_HASHICORP}).",
    )


# --------------------------------------------------------------------------
# 3. L'archive gardée est celle que la liste signée annonce.
# --------------------------------------------------------------------------
def test_l_archive_correspond_a_la_somme_publiee() -> None:
    exiger_workdir(WORKDIR, LAB_ID)
    version = _version_imposee()
    nom = f"terraform_{version}_{_plateforme()}.zip"
    publiee = _sommes_publiees(version).get(nom)
    assert publiee, message(
        en=f"`terraform_{version}_SHA256SUMS` has no line for `{nom}`.",
        fr=f"`terraform_{version}_SHA256SUMS` n'a aucune ligne pour `{nom}`.",
    )
    reelle = _sha256(_telechargement(nom).read_bytes())
    assert reelle == publiee, message(
        en=f"`telechargements/{nom}` does not match the published checksum: "
        "this archive is not HashiCorp's. Do not install it, download it "
        "again.",
        fr=f"`telechargements/{nom}` ne correspond pas à la somme publiée : "
        "cette archive n'est pas celle de HashiCorp. Ne l'installez pas, "
        "retéléchargez-la.",
    )


# --------------------------------------------------------------------------
# 4. Le binaire installé est bien celui de cette archive.
# --------------------------------------------------------------------------
def test_le_binaire_installe_vient_de_l_archive_verifiee() -> None:
    exiger_workdir(WORKDIR, LAB_ID)
    version = _version_imposee()
    nom = f"terraform_{version}_{_plateforme()}.zip"
    binaire = WORKDIR / "bin" / "terraform"
    assert binaire.is_file(), message(
        en="No `bin/terraform` in the working directory.",
        fr="Aucun `bin/terraform` dans le répertoire de travail.",
    )
    with zipfile.ZipFile(_telechargement(nom)) as archive:
        dans_archive = _sha256(archive.read("terraform"))
    assert _sha256(binaire.read_bytes()) == dans_archive, message(
        en=f"`bin/terraform` is not the `terraform` file of `{nom}`: the "
        "installed binary does not come from the checked archive.",
        fr=f"`bin/terraform` n'est pas le fichier `terraform` de `{nom}` : le "
        "binaire installé ne vient pas de l'archive vérifiée.",
    )


# --------------------------------------------------------------------------
# 5. Le cache de providers contient le provider du projet.
# --------------------------------------------------------------------------
def test_le_cache_contient_le_provider() -> None:
    exiger_workdir(WORKDIR, LAB_ID)
    dossier = WORKDIR / "cache-providers" / PROVIDER / VERSION_PROVIDER / _plateforme()
    binaires = sorted(dossier.glob("terraform-provider-random_*")) if dossier.is_dir() else []
    assert binaires, message(
        en=f"`cache-providers/` does not hold random {VERSION_PROVIDER}. "
        "Point the provider cache to this directory, then run "
        "`terraform init` in `projet/`.",
        fr=f"`cache-providers/` ne contient pas random {VERSION_PROVIDER}. "
        "Faites pointer le cache des providers sur ce répertoire, puis lancez "
        "`terraform init` dans `projet/`.",
    )


# --------------------------------------------------------------------------
# 6. Le projet se sert du cache au lieu d'une copie.
# --------------------------------------------------------------------------
def test_le_projet_se_sert_du_cache() -> None:
    exiger_workdir(WORKDIR, LAB_ID)
    installe = (WORKDIR / "projet" / ".terraform" / "providers" / PROVIDER
                / VERSION_PROVIDER / _plateforme())
    assert installe.exists() or installe.is_symlink(), message(
        en=f"`projet/` has no random {VERSION_PROVIDER} installed: run "
        "`terraform init` in it.",
        fr=f"`projet/` n'a pas random {VERSION_PROVIDER} installé : lancez-y "
        "`terraform init`.",
    )
    cache = (WORKDIR / "cache-providers").resolve()
    # Quand le cache sert, init pose un LIEN vers lui. Sans cache, il copie
    # le provider dans un vrai répertoire.
    assert installe.is_symlink() and installe.resolve().is_relative_to(cache), message(
        en="In `projet/.terraform/`, the provider is a copy, not a link to "
        "`cache-providers/`: the cache was not used by the last "
        "`terraform init`.",
        fr="Dans `projet/.terraform/`, le provider est une copie, pas un lien "
        "vers `cache-providers/` : le dernier `terraform init` ne s'est pas "
        "servi du cache.",
    )
