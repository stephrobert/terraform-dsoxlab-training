"""test_functional.py : getting-started/tf-challenge-premier-cycle-terraform

Challenge du module « Découvrir Terraform ». Sept contrôles, un par état :
format, validité, providers verrouillés, objets gérés et data source dans le
state, second plan vide, configuration inchangée par le découpage, fichier lu
intact.

Ce qui est noté vient de Terraform lui-même : codes de retour de `fmt`,
`validate` et `plan -detailed-exitcode`, plan converti en JSON, state relu par
`terraform show -json`, lock file. Le seul fichier lu directement est
`equipe.txt`, dont le contenu d'origine est connu du correcteur, et la liste des
`.tf` pour constater le découpage.

Au départ, rien n'est initialisé : les sept contrôles échouent.
"""

from __future__ import annotations

import hashlib
import json
import re
import tempfile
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

WORKDIR = workdir_lab(__file__)
LAB_ID = "tf-challenge-premier-cycle-terraform"

FICHIER_LU = "equipe.txt"
CONTENU_LU = "Alice, référente\nBruno\nChloé\n"
FICHE = "sortie/fiche.txt"
PROVIDERS = {
    "local": "registry.terraform.io/hashicorp/local",
    "random": "registry.terraform.io/hashicorp/random",
}

# La configuration d'origine, une fois sa référence cassée corrigée, telle que
# le plan JSON la décrit. Seuls comptent les objets, leur provider, et pour
# chaque argument sa valeur constante ou les objets auxquels il fait référence.
CONFIGURATION_ATTENDUE = {
    "data.local_file.equipe": ("data", "local_file", "local", {
        "filename": ("refs", ("path.module",)),
    }),
    "random_pet.nom": ("managed", "random_pet", "random", {
        "length": ("const", 2),
        "prefix": ("const", "atelier"),
    }),
    "random_integer.port": ("managed", "random_integer", "random", {
        "min": ("const", 8000),
        "max": ("const", 8999),
    }),
    "local_file.fiche": ("managed", "local_file", "local", {
        "filename": ("refs", ("path.module",)),
        "content": ("refs", (
            "data.local_file.equipe",
            "data.local_file.equipe.content",
            "random_integer.port",
            "random_integer.port.result",
            "random_pet.nom",
            "random_pet.nom.id",
        )),
    }),
}
OUTPUTS_ATTENDUS = {"nom_projet": ("random_pet.nom", "random_pet.nom.id")}


@pytest.fixture(scope="module")
def joue() -> Path:
    exiger_workdir(WORKDIR, LAB_ID)
    return WORKDIR


@pytest.fixture(scope="module")
def plan(joue: Path) -> dict | EtapeEnEchec:
    """Un plan de la configuration de l'apprenant, converti en JSON.

    Le fichier de plan est écrit hors du dossier de travail : le correcteur ne
    laisse rien derrière lui.
    """
    with tempfile.TemporaryDirectory() as dossier:
        fichier = Path(dossier) / "controle.tfplan"
        proc = terraform("plan", "-input=false", "-no-color", "-lock=false",
                         f"-out={fichier}", cwd=joue)
        if proc.returncode != 0:
            return EtapeEnEchec(message(
                en="`terraform plan` fails, so the configuration cannot be "
                f"examined. Run `terraform init`, then `terraform plan`.\n{proc.stderr[-1500:]}",
                fr="`terraform plan` échoue : la configuration ne peut pas être "
                f"examinée. Lancez `terraform init`, puis `terraform plan`.\n{proc.stderr[-1500:]}",
            ))
        show = terraform("show", "-json", str(fichier), cwd=joue)
        if show.returncode != 0:
            return EtapeEnEchec(message(
                en=f"`terraform show -json` cannot read the plan.\n{show.stderr[-1500:]}",
                fr=f"`terraform show -json` ne relit pas le plan.\n{show.stderr[-1500:]}",
            ))
        return json.loads(show.stdout)


def _ressources_du_state(cwd: Path) -> dict[str, dict]:
    proc = terraform("show", "-json", "-no-color", cwd=cwd)
    if proc.returncode != 0:
        return {}
    etat = json.loads(proc.stdout)
    ressources = etat.get("values", {}).get("root_module", {}).get("resources", [])
    return {r["address"]: r for r in ressources}


def _normaliser(expressions: dict) -> dict:
    """Valeur constante ou références de chaque argument, sans le reste."""
    sortie = {}
    for nom, expr in expressions.items():
        if "constant_value" in expr:
            sortie[nom] = ("const", expr["constant_value"])
        else:
            sortie[nom] = ("refs", tuple(sorted(set(expr.get("references", [])))))
    return sortie


# --------------------------------------------------------------------------
# 1. Le code est au format canonique.
# --------------------------------------------------------------------------
def test_le_code_est_au_format_canonique(joue: Path) -> None:
    proc = terraform("fmt", "-check", "-recursive", "-no-color", cwd=joue)
    assert proc.returncode == 0, message(
        en="`terraform fmt -check -recursive` reports files that are not in "
        f"canonical format:\n{proc.stdout.strip()}",
        fr="`terraform fmt -check -recursive` signale des fichiers qui ne sont "
        f"pas au format canonique :\n{proc.stdout.strip()}",
    )


# --------------------------------------------------------------------------
# 2. La configuration est valide.
# --------------------------------------------------------------------------
def test_la_configuration_est_valide(joue: Path) -> None:
    proc = terraform("validate", "-no-color", cwd=joue)
    assert proc.returncode == 0, message(
        en="`terraform validate` refuses the configuration (the folder must be "
        f"initialized first):\n{proc.stderr[-1500:]}",
        fr="`terraform validate` refuse la configuration (le dossier doit "
        f"d'abord être initialisé) :\n{proc.stderr[-1500:]}",
    )


# --------------------------------------------------------------------------
# 3. Chaque provider a une source, une contrainte, et le lock file le retient.
# --------------------------------------------------------------------------
def test_chaque_provider_est_declare_et_verrouille(joue: Path, plan: dict) -> None:
    config = plan.get("configuration", {}).get("provider_config", {})
    lock = joue / ".terraform.lock.hcl"
    assert lock.is_file(), message(
        en="`.terraform.lock.hcl` is missing: it is written by `terraform init`.",
        fr="`.terraform.lock.hcl` est absent : c'est `terraform init` qui l'écrit.",
    )
    texte_lock = lock.read_text(encoding="utf-8")
    for nom, source in PROVIDERS.items():
        bloc = config.get(nom, {})
        assert bloc.get("full_name") == source, message(
            en=f"The `{nom}` provider must come from `{source.removeprefix('registry.terraform.io/')}`.",
            fr=f"Le provider `{nom}` doit venir de `{source.removeprefix('registry.terraform.io/')}`.",
        )
        contrainte = bloc.get("version_constraint", "")
        assert contrainte, message(
            en=f"The `{nom}` provider has no version constraint: the next "
            "`init -upgrade` can bring any version.",
            fr=f"Le provider `{nom}` n'a pas de contrainte de version : le "
            "prochain `init -upgrade` peut amener n'importe quelle version.",
        )
        verrou = re.search(
            r'provider "' + re.escape(source) + r'" \{(.*?)\n\}', texte_lock, re.S)
        assert verrou, message(
            en=f"`.terraform.lock.hcl` does not lock `{source}`.",
            fr=f"`.terraform.lock.hcl` ne verrouille pas `{source}`.",
        )
        # La version verrouillée, pas la contrainte du lock : `init` ne réécrit
        # pas cette dernière quand la version retenue la satisfait déjà (voir
        # `contrainte_admet` dans conftest.py).
        version = re.search(r'\bversion\s*=\s*"([^"]+)"', verrou.group(1))
        assert version and contrainte_admet(contrainte, version.group(1)), message(
            en=f"The lock file holds `{nom}` {version.group(1) if version else '?'}, "
            f"which the `{contrainte}` constraint refuses: run `terraform init -upgrade`.",
            fr=f"Le lock file retient `{nom}` {version.group(1) if version else '?'}, "
            f"que la contrainte `{contrainte}` refuse : lancez `terraform init -upgrade`.",
        )


# --------------------------------------------------------------------------
# 4. Le state porte les objets créés, et le fichier lu en data source.
# --------------------------------------------------------------------------
def test_le_state_porte_les_objets_crees_et_la_data_source(joue: Path) -> None:
    ressources = _ressources_du_state(joue)
    assert ressources, message(
        en="The state is empty: the configuration has not been applied.",
        fr="Le state est vide : la configuration n'a pas été appliquée.",
    )
    for adresse, (mode, *_reste) in CONFIGURATION_ATTENDUE.items():
        assert adresse in ressources, message(
            en=f"`{adresse}` is missing from the state.",
            fr=f"`{adresse}` est absent du state.",
        )
        assert ressources[adresse]["mode"] == mode, message(
            en=f"`{adresse}` is in `{ressources[adresse]['mode']}` mode, `{mode}` expected.",
            fr=f"`{adresse}` est en mode `{ressources[adresse]['mode']}`, `{mode}` attendu.",
        )
    geres_lu = [a for a, r in ressources.items()
                if r["mode"] == "managed" and r["values"].get("filename", "").endswith(FICHIER_LU)]
    assert not geres_lu, message(
        en=f"`{FICHIER_LU}` must be read, not managed: {geres_lu} would rewrite or delete it.",
        fr=f"`{FICHIER_LU}` doit être lu, pas géré : {geres_lu} le réécrirait ou le supprimerait.",
    )
    fiche = joue / FICHE
    contenu = ressources["local_file.fiche"]["values"].get("content")
    assert fiche.is_file() and fiche.read_text(encoding="utf-8") == contenu, message(
        en=f"`{FICHE}` does not hold what the state says: run `terraform apply`.",
        fr=f"`{FICHE}` ne porte pas ce que dit le state : lancez `terraform apply`.",
    )


# --------------------------------------------------------------------------
# 5. Un second plan n'annonce rien.
# --------------------------------------------------------------------------
def test_un_second_plan_n_annonce_rien(joue: Path) -> None:
    proc = terraform("plan", "-detailed-exitcode", "-input=false", "-no-color",
                     "-lock=false", cwd=joue)
    assert proc.returncode == 0, message(
        en=f"`terraform plan -detailed-exitcode` returns {proc.returncode}, 0 expected "
        "(1: error, 2: changes pending).\n" + (proc.stderr or proc.stdout)[-1500:],
        fr=f"`terraform plan -detailed-exitcode` rend {proc.returncode}, 0 attendu "
        "(1 : erreur, 2 : changements en attente).\n" + (proc.stderr or proc.stdout)[-1500:],
    )


# --------------------------------------------------------------------------
# 6. Le découpage en fichiers n'a rien changé aux objets.
# --------------------------------------------------------------------------
def test_le_decoupage_n_a_rien_change_aux_objets(joue: Path, plan: dict) -> None:
    fichiers = sorted(p.name for p in joue.glob("*.tf"))
    assert len(fichiers) >= 3, message(
        en=f"The configuration still fits in {fichiers}: split it into themed "
        "files (versions, data, resources, outputs).",
        fr=f"La configuration tient encore dans {fichiers} : découpez-la en "
        "fichiers thématiques (versions, données, ressources, sorties).",
    )
    module = plan.get("configuration", {}).get("root_module", {})
    obtenu = {
        r["address"]: (r["mode"], r["type"], r["provider_config_key"],
                       _normaliser(r.get("expressions", {})))
        for r in module.get("resources", [])
    }
    assert obtenu == CONFIGURATION_ATTENDUE, message(
        en="The objects described are no longer those of the original "
        "configuration. Keep their names and arguments: only fix the broken "
        f"reference.\nExpected: {sorted(CONFIGURATION_ATTENDUE)}\nObtained: {sorted(obtenu)}",
        fr="Les objets décrits ne sont plus ceux de la configuration d'origine. "
        "Gardez leurs noms et leurs arguments : corrigez seulement la référence "
        f"cassée.\nAttendu : {sorted(CONFIGURATION_ATTENDUE)}\nObtenu : {sorted(obtenu)}",
    )
    sorties = {
        nom: tuple(sorted(set(o.get("expression", {}).get("references", []))))
        for nom, o in module.get("outputs", {}).items()
    }
    assert sorties == OUTPUTS_ATTENDUS, message(
        en=f"The outputs changed: {sorted(sorties)} instead of {sorted(OUTPUTS_ATTENDUS)}.",
        fr=f"Les outputs ont changé : {sorted(sorties)} au lieu de {sorted(OUTPUTS_ATTENDUS)}.",
    )


# --------------------------------------------------------------------------
# 7. Le fichier lu est intact, et c'est bien lui que la data source a lu.
# --------------------------------------------------------------------------
def test_le_fichier_lu_est_intact(joue: Path) -> None:
    fichier = joue / FICHIER_LU
    assert fichier.is_file(), message(
        en=f"`{FICHIER_LU}` has disappeared: it belongs to the team, not to Terraform.",
        fr=f"`{FICHIER_LU}` a disparu : il appartient à l'équipe, pas à Terraform.",
    )
    attendu = hashlib.sha256(CONTENU_LU.encode()).hexdigest()
    assert hashlib.sha256(fichier.read_bytes()).hexdigest() == attendu, message(
        en=f"`{FICHIER_LU}` has been modified: it must keep its original content.",
        fr=f"`{FICHIER_LU}` a été modifié : il doit garder son contenu d'origine.",
    )
    lu = _ressources_du_state(joue).get("data.local_file.equipe", {})
    assert lu.get("values", {}).get("content") == CONTENU_LU, message(
        en=f"The state holds no reading of `{FICHIER_LU}` by `data.local_file.equipe`.",
        fr=f"Le state ne porte aucune lecture de `{FICHIER_LU}` par `data.local_file.equipe`.",
    )
