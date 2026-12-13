"""Tests fonctionnels du lab « structurer un live repo Terragrunt ».

Le point de départ est un live repo dont trois units, sur deux environnements,
recopient la source du module, le mot d'accueil et le nom de leur
environnement. L'apprenant le restructure : la source et le mot d'accueil dans
`live/_env/message.hcl`, l'environnement déduit du chemin dans `live/root.hcl`.

Aucun test ne juge la forme des fichiers. Chaque test travaille sur une COPIE
du dossier de l'apprenant, y fait le changement qu'une équipe ferait (changer
le mot d'accueil, ajouter un environnement, déplacer le module), puis lit ce que
Terragrunt en tire : `terragrunt render --json` pour la configuration fusionnée,
un plan converti en JSON pour ce que le moteur ferait. Le dossier de
l'apprenant n'est jamais modifié.

Versions mesurées : Terragrunt 1.2.4, Terraform 1.17.3, hashicorp/local 2.9.1.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from conftest import EtapeEnEchec, exiger_workdir, message, workdir_lab

WORKDIR = workdir_lab(__file__)
LAB_ID = "terragrunt-live-repo-root-env"
FICHIER_ENV = Path("live/_env/message.hcl")
MOT = "bienvenue"

# unit -> (nom du fichier produit, page)
UNITS = {
    "live/recette/catalogue": ("catalogue.txt", "catalogue"),
    "live/recette/panier": ("panier.txt", "panier"),
    "live/production/catalogue": ("catalogue.txt", "catalogue"),
}


def _contenu(mot: str, page: str, env: str) -> str:
    return f"{mot} sur {page} en {env}"


def _env_du_unit(unit: str) -> str:
    return Path(unit).parent.name


# ── Terragrunt ───────────────────────────────────────────────────────────────

def _terragrunt(*args: str, cwd: Path, cache: Path) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env.update({
        "TG_TF_PATH": "terraform",
        "TG_NON_INTERACTIVE": "true",
        "TF_IN_AUTOMATION": "1",
        "TF_PLUGIN_CACHE_DIR": str(cache),
    })
    return subprocess.run(
        ["terragrunt", *args],
        cwd=cwd, env=env, capture_output=True, text=True, check=False,
    )


def _dernieres_lignes(texte: str, n: int = 6) -> str:
    lignes = [ligne for ligne in texte.strip().splitlines() if ligne.strip()]
    return "\n".join(lignes[-n:])


def _render(racine: Path, unit: str, cache: Path) -> dict:
    proc = _terragrunt("render", "--json", cwd=racine / unit, cache=cache)
    if proc.returncode != 0:
        raise EtapeEnEchec(message(
            en=f"`terragrunt render --json` fails in {unit}:\n{_dernieres_lignes(proc.stderr)}",
            fr=f"`terragrunt render --json` échoue dans {unit} :\n{_dernieres_lignes(proc.stderr)}",
        ))
    return json.loads(proc.stdout)


# ── La copie de travail du correcteur ────────────────────────────────────────

@pytest.fixture
def copie(tmp_path: Path) -> Path:
    exiger_workdir(WORKDIR, LAB_ID)
    cible = tmp_path / "repo"
    shutil.copytree(
        WORKDIR, cible,
        ignore=shutil.ignore_patterns(".terragrunt-cache", ".terraform", "*.tfstate*", "tfplan"),
    )
    return cible


@pytest.fixture(scope="module")
def cache(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return tmp_path_factory.mktemp("plugins")


def _exiger_fichier_env(racine: Path) -> Path:
    fichier = racine / FICHIER_ENV
    if not fichier.is_file():
        raise EtapeEnEchec(message(
            en=f"{FICHIER_ENV} is missing: the module source and the welcome word go there.",
            fr=f"{FICHIER_ENV} est absent : la source du module et le mot d'accueil s'y trouvent.",
        ))
    return fichier


def _remplacer(fichier: Path, ancien: str, nouveau: str) -> None:
    texte = fichier.read_text()
    if ancien not in texte:
        raise EtapeEnEchec(message(
            en=f"{FICHIER_ENV} does not contain {ancien!r}: it must carry this value, written once.",
            fr=f"{FICHIER_ENV} ne contient pas {ancien!r} : il doit porter cette valeur, écrite une seule fois.",
        ))
    fichier.write_text(texte.replace(ancien, nouveau))


def _verifier_contenus_de_depart(racine: Path, cache: Path) -> None:
    """Chaque unit produit toujours exactement ce qu'il produisait au départ."""
    for unit, (nom, page) in UNITS.items():
        inputs = _render(racine, unit, cache).get("inputs") or {}
        attendu = _contenu(MOT, page, _env_du_unit(unit))
        assert inputs.get("content") == attendu, message(
            en=f"{unit} now writes {inputs.get('content')!r} instead of {attendu!r}: "
               "restructuring must not change what a unit produces.",
            fr=f"{unit} écrit maintenant {inputs.get('content')!r} au lieu de {attendu!r} : "
               "restructurer ne doit pas changer ce qu'un unit produit.",
        )
        assert str(inputs.get("filename", "")).endswith(f"/{unit}/{nom}"), message(
            en=f"{unit} no longer writes {nom} in its own folder: {inputs.get('filename')!r}.",
            fr=f"{unit} n'écrit plus {nom} dans son propre dossier : {inputs.get('filename')!r}.",
        )


# ── Les tests ────────────────────────────────────────────────────────────────

def test_le_mot_d_accueil_n_est_ecrit_qu_une_fois(copie: Path, cache: Path) -> None:
    """Changer le mot dans _env change le contenu des trois units."""
    _verifier_contenus_de_depart(copie, cache)
    _remplacer(_exiger_fichier_env(copie), f'"{MOT}"', '"salut"')
    for unit, (_, page) in UNITS.items():
        contenu = (_render(copie, unit, cache).get("inputs") or {}).get("content")
        attendu = _contenu("salut", page, _env_du_unit(unit))
        assert contenu == attendu, message(
            en=f"The welcome word was changed in {FICHIER_ENV} only, and {unit} still writes "
               f"{contenu!r}. Every unit must read the word from there.",
            fr=f"Le mot d'accueil a été changé dans {FICHIER_ENV} seulement, et {unit} écrit "
               f"encore {contenu!r}. Chaque unit doit lire le mot à cet endroit.",
        )


def test_l_environnement_se_deduit_du_chemin(copie: Path, cache: Path) -> None:
    """Un unit recopié sous un nouveau dossier d'environnement porte ce nom."""
    _verifier_contenus_de_depart(copie, cache)
    shutil.copytree(copie / "live/recette/panier", copie / "live/preprod/panier")
    inputs = _render(copie, "live/preprod/panier", cache).get("inputs") or {}
    attendu = _contenu(MOT, "panier", "preprod")
    assert inputs.get("content") == attendu, message(
        en=f"A copy of recette/panier placed in live/preprod/ writes {inputs.get('content')!r} "
           f"instead of {attendu!r}. The environment name must come from the folder, not "
           "from the unit.",
        fr=f"Une copie de recette/panier posée dans live/preprod/ écrit {inputs.get('content')!r} "
           f"au lieu de {attendu!r}. Le nom de l'environnement doit venir du dossier, pas du "
           "unit.",
    )


def test_la_source_du_module_vient_de_env(copie: Path, cache: Path) -> None:
    """Les trois units prennent la source écrite dans _env, aucun ne garde la sienne."""
    _verifier_contenus_de_depart(copie, cache)
    _remplacer(_exiger_fichier_env(copie), "modules/message", "modules/introuvable")
    for unit in UNITS:
        source = (_render(copie, unit, cache).get("terraform") or {}).get("source") or ""
        assert "modules/introuvable" in source, message(
            en=f"The source was changed in {FICHIER_ENV} only, and {unit} still uses "
               f"{source!r}. A unit that declares its own terraform block overrides _env.",
            fr=f"La source a été changée dans {FICHIER_ENV} seulement, et {unit} utilise "
               f"encore {source!r}. Un unit qui déclare son propre bloc terraform passe "
               "devant _env.",
        )


def test_deplacer_le_module_ne_coute_qu_un_fichier(copie: Path, cache: Path) -> None:
    """Module déplacé, _env seul corrigé : chaque unit planifie son fichier."""
    fichier_env = _exiger_fichier_env(copie)
    (copie / "modules/message").rename(copie / "modules/message-v2")
    _remplacer(fichier_env, "modules/message", "modules/message-v2")
    for unit, (nom, page) in UNITS.items():
        dossier = copie / unit
        plan = _terragrunt("plan", "-input=false", "-out=tfplan", cwd=dossier, cache=cache)
        assert plan.returncode == 0, message(
            en=f"The module moved to modules/message-v2 and only {FICHIER_ENV} was "
               f"corrected: the plan of {unit} fails.\n{_dernieres_lignes(plan.stderr)}",
            fr=f"Le module a été déplacé dans modules/message-v2 et seul {FICHIER_ENV} a été "
               f"corrigé : le plan de {unit} échoue.\n{_dernieres_lignes(plan.stderr)}",
        )
        montre = _terragrunt("show", "-json", "tfplan", cwd=dossier, cache=cache)
        assert montre.returncode == 0, _dernieres_lignes(montre.stderr)
        changements = json.loads(montre.stdout).get("resource_changes") or []
        fichiers = [c["change"]["after"] for c in changements if c.get("type") == "local_file"]
        attendu = _contenu(MOT, page, _env_du_unit(unit))
        assert len(fichiers) == 1 and fichiers[0].get("content") == attendu, message(
            en=f"The plan of {unit} must create one file with {attendu!r}, it announces {fichiers}.",
            fr=f"Le plan de {unit} doit créer un fichier qui contient {attendu!r}, il annonce {fichiers}.",
        )
        assert str(fichiers[0].get("filename", "")).endswith(f"/{unit}/{nom}"), message(
            en=f"The plan of {unit} writes {fichiers[0].get('filename')!r}, not {nom} in the unit folder.",
            fr=f"Le plan de {unit} écrit {fichiers[0].get('filename')!r}, pas {nom} dans le dossier du unit.",
        )
