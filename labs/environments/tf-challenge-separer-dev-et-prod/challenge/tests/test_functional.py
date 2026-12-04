"""test_functional.py : environments/tf-challenge-separer-dev-et-prod

Challenge du module « Environnements ». Sept contrôles, un par état, lus dans
les states, les configurations de backend, des plans, le disque et git :

1. dev et prod ont deux states distincts, aux emplacements demandés, venus de
   leur configuration partielle, et de lineages différents ;
2. un `plan -destroy` sur dev ne touche aucun objet de prod ;
3. dev et prod portent les valeurs de leur fichier de valeurs ;
4. chaque environnement lit le domaine publié par la plateforme ;
5. le state de la plateforme ne contient plus le mot de passe d'administration ;
6. le workspace `recette` n'existe plus, ni ses objets ;
7. git ignore les states, et garde le lock file.

La préparation (`setup.yaml`) fait du répertoire un dépôt git, applique la
plateforme et `app` dans trois workspaces, et retient dans
`$LAB_STATE_DIR/challenge.json` le domaine publié et le mot de passe
d'administration. Au départ, les sept contrôles échouent.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

import pytest

from conftest import EtapeEnEchec, exiger_workdir, message, terraform, workdir_lab

pytestmark = pytest.mark.no_replay

WORKDIR = workdir_lab(__file__)
LAB_ID = "tf-challenge-separer-dev-et-prod"
ENVS = ("dev", "prod")
VALEURS = {"dev": {"instances": 1, "memoire_mo": 512},
           "prod": {"instances": 3, "memoire_mo": 2048}}
CONFIG_BACKEND = "etat.local.tfbackend"


def _dossier(env: str) -> Path:
    return WORKDIR / "envs" / env


def _emplacement(env: str) -> Path:
    return WORKDIR / "etats" / f"{env}.tfstate"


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

def _state(env: str) -> dict:
    dossier = _dossier(env)
    proc = terraform("state", "pull", cwd=dossier) if dossier.is_dir() else None
    if proc is None or proc.returncode != 0 or not proc.stdout.strip():
        raise EtapeEnEchec(message(
            en=f"No state can be read in `envs/{env}/`: the configuration is "
            "missing, not initialized, or not applied.",
            fr=f"Aucun state lisible dans `envs/{env}/` : la configuration manque, "
            "n'est pas initialisée, ou n'est pas appliquée.",
        ))
    return json.loads(proc.stdout)


def _ressources(etat: dict, mode: str, type_: str) -> list[dict]:
    return [i["attributes"] for r in etat.get("resources", [])
            if r.get("mode") == mode and r["type"] == type_ for i in r["instances"]]


def _conf(etat: dict) -> dict[str, str]:
    """Le service.conf géré par ce state, lu dans le state, en clés et valeurs."""
    fichiers = _ressources(etat, "managed", "local_file")
    if not fichiers:
        return {}
    lignes = (ligne.split(" = ", 1) for ligne in fichiers[0]["content"].splitlines())
    return {cle: valeur for cle, valeur in (ligne for ligne in lignes if len(ligne) == 2)}


# --------------------------------------------------------------------------
# 1. Deux states distincts, aux emplacements de la configuration partielle.
# --------------------------------------------------------------------------
def test_dev_et_prod_ont_chacun_leur_state() -> None:
    exiger_workdir(WORKDIR, LAB_ID)
    lineages = {}
    for env in ENVS:
        config = _dossier(env) / CONFIG_BACKEND
        assert config.is_file(), message(
            en=f"`envs/{env}/{CONFIG_BACKEND}` is missing.",
            fr=f"`envs/{env}/{CONFIG_BACKEND}` manque.",
        )
        dans_le_code = [f.name for f in sorted(_dossier(env).glob("*.tf"))
                        if f"{env}.tfstate" in f.read_text()]
        assert not dans_le_code, message(
            en=f"The location of the {env} state is written in {dans_le_code}: it "
            f"must come only from `{CONFIG_BACKEND}`.",
            fr=f"L'emplacement du state de {env} est écrit dans {dans_le_code} : il "
            f"ne doit venir que de `{CONFIG_BACKEND}`.",
        )
        initialise = _dossier(env) / ".terraform" / "terraform.tfstate"
        backend = json.loads(initialise.read_text()).get("backend", {}) \
            if initialise.is_file() else {}
        chemin = (backend.get("config") or {}).get("path")
        assert chemin and (_dossier(env) / chemin).resolve() == _emplacement(env).resolve(), \
            message(
            en=f"The backend of `envs/{env}/` points to {chemin!r}, not to "
            f"`etats/{env}.tfstate`.",
            fr=f"Le backend de `envs/{env}/` pointe {chemin!r}, pas "
            f"`etats/{env}.tfstate`.",
        )
        lineages[env] = _state(env).get("lineage")
    assert lineages["dev"] != lineages["prod"], message(
        en="dev and prod share the same lineage: they are copies of one state.",
        fr="dev et prod ont le même lineage : ce sont des copies d'un même state.",
    )


# --------------------------------------------------------------------------
# 2. Détruire dev ne touche pas prod.
# --------------------------------------------------------------------------
def test_detruire_dev_ne_touche_pas_prod() -> None:
    _state("dev")
    with tempfile.TemporaryDirectory() as dossier:
        plan = f"{dossier}/destruction.tfplan"
        proc = terraform("plan", "-destroy", "-input=false", "-no-color", "-lock=false",
                         f"-out={plan}", cwd=_dossier("dev"))
        if proc.returncode != 0:
            raise EtapeEnEchec(message(
                en=f"`terraform plan -destroy` fails in `envs/dev/`.\n{proc.stderr[-1200:]}",
                fr=f"`terraform plan -destroy` échoue dans `envs/dev/`.\n"
                f"{proc.stderr[-1200:]}",
            ))
        show = terraform("show", "-json", plan, cwd=_dossier("dev"))
    detruits = [c for c in json.loads(show.stdout).get("resource_changes", [])
                if "delete" in c["change"]["actions"]]
    fichiers = [str((c["change"]["before"] or {}).get("filename", "")) for c in detruits
                if c["type"] == "local_file"]
    assert detruits and fichiers and all("/dev/" in f for f in fichiers), message(
        en=f"A `plan -destroy` in `envs/dev/` would delete {fichiers}: it must "
        "delete the dev objects, and those only.",
        fr=f"Un `plan -destroy` dans `envs/dev/` supprimerait {fichiers} : il doit "
        "supprimer les objets de dev, et eux seuls.",
    )


# --------------------------------------------------------------------------
# 3. Chaque environnement porte ses valeurs, venues d'un fichier de valeurs.
# --------------------------------------------------------------------------
def test_chaque_environnement_porte_ses_valeurs() -> None:
    for env in ENVS:
        conf = _conf(_state(env))
        for cle, valeur in VALEURS[env].items():
            assert conf.get(cle) == str(valeur), message(
                en=f"In {env}, `{cle}` is {conf.get(cle)!r}, {valeur} expected.",
                fr=f"En {env}, `{cle}` vaut {conf.get(cle)!r}, {valeur} attendu.",
            )
        fichiers = sorted(p.name for p in _dossier(env).glob("*.tfvars"))
        assert fichiers, message(
            en=f"`envs/{env}/` has no `.tfvars` file: the values of {env} must live "
            "in its values file.",
            fr=f"`envs/{env}/` n'a aucun fichier `.tfvars` : les valeurs de {env} "
            "doivent vivre dans son fichier de valeurs.",
        )


# --------------------------------------------------------------------------
# 4. Chaque environnement lit le domaine publié par la plateforme.
# --------------------------------------------------------------------------
def test_les_environnements_lisent_la_plateforme(terrain: dict) -> None:
    for env in ENVS:
        etat = _state(env)
        lus = _ressources(etat, "data", "terraform_remote_state")
        assert lus, message(
            en=f"The {env} state does not read the platform state: no "
            "`terraform_remote_state` data source.",
            fr=f"Le state de {env} ne lit pas celui de la plateforme : aucune data "
            "source `terraform_remote_state`.",
        )
        en_dur = sorted(f.name for f in _dossier(env).iterdir()
                        if f.is_file() and f.suffix in (".tf", ".tfvars")
                        and terrain["domaine"] in f.read_text())
        assert not en_dur, message(
            en=f"The platform domain is written by hand in `envs/{env}/` "
            f"({', '.join(en_dur)}): it must come from the platform state.",
            fr=f"Le domaine de la plateforme est écrit à la main dans `envs/{env}/` "
            f"({', '.join(en_dur)}) : il doit venir du state de la plateforme.",
        )
        domaine = _conf(etat).get("domaine")
        assert domaine == terrain["domaine"], message(
            en=f"In {env}, the domain is {domaine!r}; the platform publishes "
            f"{terrain['domaine']!r}.",
            fr=f"En {env}, le domaine vaut {domaine!r} ; la plateforme publie "
            f"{terrain['domaine']!r}.",
        )


# --------------------------------------------------------------------------
# 5. La plateforme ne garde plus le mot de passe d'administration.
# --------------------------------------------------------------------------
def test_la_plateforme_ne_garde_plus_le_mot_de_passe(terrain: dict) -> None:
    proc = terraform("state", "pull", cwd=WORKDIR / "plateforme")
    assert proc.returncode == 0 and proc.stdout.strip(), message(
        en="The platform state cannot be read.",
        fr="Le state de la plateforme est illisible.",
    )
    assert terrain["mot_de_passe_admin"] not in proc.stdout, message(
        en="The platform state still holds the administration password, even "
        "if the output is marked `sensitive`.",
        fr="Le state de la plateforme contient encore le mot de passe "
        "d'administration, même si l'output est marqué `sensitive`.",
    )


# --------------------------------------------------------------------------
# 6. Le workspace recette n'existe plus, ni ses objets.
# --------------------------------------------------------------------------
def test_le_workspace_recette_est_retire_sans_orphelin() -> None:
    exiger_workdir(WORKDIR, LAB_ID)
    reste = WORKDIR / "app" / "terraform.tfstate.d" / "recette"
    assert not reste.exists(), message(
        en="The `recette` workspace still exists in `app/`.",
        fr="Le workspace `recette` existe encore dans `app/`.",
    )
    orphelin = WORKDIR / "sorties" / "recette" / "service.conf"
    assert not orphelin.exists(), message(
        en="`sorties/recette/service.conf` is still there: the workspace was "
        "deleted without destroying its objects.",
        fr="`sorties/recette/service.conf` est toujours là : le workspace a été "
        "supprimé sans détruire ses objets.",
    )


# --------------------------------------------------------------------------
# 7. git ignore les states et garde le lock file.
# --------------------------------------------------------------------------
def _ignore(chemin: str) -> bool:
    proc = subprocess.run(["git", "check-ignore", "-q", "--no-index", chemin], cwd=WORKDIR,
                          capture_output=True, check=False)
    return proc.returncode == 0


def test_git_ignore_les_states_et_garde_le_lock() -> None:
    exiger_workdir(WORKDIR, LAB_ID)
    for chemin in ("etats/dev.tfstate", "etats/prod.tfstate", "plateforme/terraform.tfstate"):
        assert _ignore(chemin), message(
            en=f"`git check-ignore` does not ignore `{chemin}`: a state would be "
            "committed.",
            fr=f"`git check-ignore` n'ignore pas `{chemin}` : un state serait "
            "commité.",
        )
    for env in ENVS:
        chemin = f"envs/{env}/.terraform.lock.hcl"
        assert not _ignore(chemin), message(
            en=f"`git check-ignore` ignores `{chemin}`: the lock file must be "
            "committed, so everyone uses the same providers.",
            fr=f"`git check-ignore` ignore `{chemin}` : le lock file doit être "
            "commité, pour que tout le monde utilise les mêmes providers.",
        )
