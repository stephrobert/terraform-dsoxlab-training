"""test_functional.py : write-code/tf-challenge-decrire-et-parametrer

Challenge du module « Écrire du code : décrire ». Sept contrôles, un par état :
configuration aliasée, versions exigées, valeurs invalides refusées, valeurs
de prod qui l'emportent, outputs, préfixe calculé une seule fois, un seul
`depends_on`.

Ce qui est noté vient de Terraform : plan converti en JSON (section
`configuration`), state, `terraform output -json`, lock file, et deux fichiers
de valeurs que le correcteur fournit lui-même. Le code n'est lu que pour deux
faits que Terraform n'expose nulle part : `required_version`, et l'absence des
noms d'événement écrits en dur.

Au départ, rien n'est initialisé et `prod.tfvars` n'existe pas : les sept
contrôles échouent.
"""

from __future__ import annotations

import hashlib
import json
import re
import tempfile
from pathlib import Path

import pytest

from conftest import EtapeEnEchec, exiger_workdir, message, terraform, workdir_lab

WORKDIR = workdir_lab(__file__)
LAB_ID = "tf-challenge-decrire-et-parametrer"

PROD = "prod.tfvars"
TFVARS_EQUIPE = "terraform.tfvars"
CONTENU_TFVARS_EQUIPE = 'evenement = "stand-nantes"\nannee     = 2027\nnb_ecrans = 3\n'
PREFIXE_PROD = "stand-lyon-2027"
ECRANS_PROD = 5
VERSION_RANDOM = "3.9.1"
ARCHIVE = "local_file.archive_programme"
FICHIERS = ("local_file.affiche", "local_file.programme", ARCHIVE)
DEPENDANCE_UTILE = {"terraform_data.controle": ["local_file.programme"]}
NOMS_EN_DUR = ("stand-nantes", "stand-lyon")


@pytest.fixture(scope="module")
def joue() -> Path:
    exiger_workdir(WORKDIR, LAB_ID)
    return WORKDIR


def _plan_json(cwd: Path, *options: str) -> dict:
    """Un plan avec les valeurs de prod, converti en JSON. Lève EtapeEnEchec."""
    with tempfile.TemporaryDirectory() as dossier:
        fichier = Path(dossier) / "controle.tfplan"
        proc = terraform("plan", "-input=false", "-no-color", "-lock=false",
                         f"-var-file={PROD}", *options, f"-out={fichier}", cwd=cwd)
        if proc.returncode != 0:
            raise EtapeEnEchec(message(
                en=f"`terraform plan -var-file={PROD}` fails, so the configuration "
                f"cannot be examined.\n{proc.stderr[-1500:]}",
                fr=f"`terraform plan -var-file={PROD}` échoue : la configuration ne "
                f"peut pas être examinée.\n{proc.stderr[-1500:]}",
            ))
        show = terraform("show", "-json", str(fichier), cwd=cwd)
        if show.returncode != 0:
            raise EtapeEnEchec(message(
                en=f"`terraform show -json` cannot read the plan.\n{show.stderr[-1500:]}",
                fr=f"`terraform show -json` ne relit pas le plan.\n{show.stderr[-1500:]}",
            ))
        return json.loads(show.stdout)


@pytest.fixture(scope="module")
def plan(joue: Path) -> dict | EtapeEnEchec:
    try:
        return _plan_json(joue)
    except EtapeEnEchec as echec:
        return echec


def _ressources_config(plan: dict) -> dict[str, dict]:
    module = plan.get("configuration", {}).get("root_module", {})
    return {r["address"]: r for r in module.get("resources", [])}


def _etat(cwd: Path) -> dict:
    proc = terraform("show", "-json", "-no-color", cwd=cwd)
    if proc.returncode != 0:
        return {}
    return json.loads(proc.stdout).get("values", {})


def _ressources_etat(cwd: Path) -> dict[str, dict]:
    return {r["address"]: r for r in _etat(cwd).get("root_module", {}).get("resources", [])}


def _references(ressource: dict, argument: str) -> list[str]:
    return ressource.get("expressions", {}).get(argument, {}).get("references", [])


# --------------------------------------------------------------------------
# 1. L'archive passe par la configuration aliasée, le reste par défaut.
# --------------------------------------------------------------------------
def test_l_archive_passe_par_la_configuration_aliasee(plan: dict) -> None:
    ressources = _ressources_config(plan)
    assert ARCHIVE in ressources, message(
        en=f"`{ARCHIVE}` has disappeared from the configuration.",
        fr=f"`{ARCHIVE}` a disparu de la configuration.",
    )
    cle = ressources[ARCHIVE]["provider_config_key"]
    assert cle == "local.archives", message(
        en=f"`{ARCHIVE}` uses the `{cle}` provider configuration: it must go "
        "through the `local` configuration aliased `archives`.",
        fr=f"`{ARCHIVE}` utilise la configuration de provider `{cle}` : elle doit "
        "passer par la configuration `local` d'alias `archives`.",
    )
    for adresse in FICHIERS:
        if adresse != ARCHIVE:
            assert ressources.get(adresse, {}).get("provider_config_key") == "local", message(
                en=f"`{adresse}` must stay on the default `local` configuration.",
                fr=f"`{adresse}` doit rester sur la configuration `local` par défaut.",
            )


# --------------------------------------------------------------------------
# 2. La version de Terraform est exigée, celle de random est exacte et verrouillée.
# --------------------------------------------------------------------------
def test_les_versions_exigees_sont_posees_et_verrouillees(joue: Path, plan: dict) -> None:
    code = "\n".join(p.read_text(encoding="utf-8") for p in sorted(joue.glob("*.tf")))
    assert re.search(r"^\s*required_version\s*=", code, re.M), message(
        en="No `required_version`: nothing stops an older Terraform from "
        "running this configuration.",
        fr="Aucun `required_version` : rien n'empêche un Terraform trop ancien "
        "de jouer cette configuration.",
    )
    contrainte = plan.get("configuration", {}).get("provider_config", {}).get(
        "random", {}).get("version_constraint", "")
    assert contrainte.replace("=", "").strip() == VERSION_RANDOM, message(
        en=f"The `random` provider accepts `{contrainte or 'any version'}`: it must "
        f"be pinned to exactly {VERSION_RANDOM}.",
        fr=f"Le provider `random` accepte `{contrainte or 'toute version'}` : il doit "
        f"être épinglé exactement sur {VERSION_RANDOM}.",
    )
    lock = joue / ".terraform.lock.hcl"
    texte = lock.read_text(encoding="utf-8") if lock.is_file() else ""
    bloc = re.search(r'provider "registry\.terraform\.io/hashicorp/random" \{(.*?)\n\}', texte, re.S)
    version = re.search(r'\bversion\s*=\s*"([^"]+)"', bloc.group(1)) if bloc else None
    assert version and version.group(1) == VERSION_RANDOM, message(
        en=f"The lock file does not hold `random` {VERSION_RANDOM}: run `terraform "
        "init -upgrade` after changing the constraint.",
        fr=f"Le lock file ne retient pas `random` {VERSION_RANDOM} : lancez `terraform "
        "init -upgrade` après avoir changé la contrainte.",
    )


# --------------------------------------------------------------------------
# 3. Une valeur invalide est refusée au plan, par le type ou par la validation.
# --------------------------------------------------------------------------
def test_une_valeur_invalide_est_refusee_au_plan(joue: Path, plan: dict) -> None:
    cas = {
        "hors-plage": ("nb_ecrans = 12\n", "Invalid value for variable",
                       "a validation rule must refuse 12 screens (1 to 6 allowed)",
                       "une règle de validation doit refuser 12 écrans (1 à 6 admis)"),
        "mauvais-type": ('nb_ecrans = "beaucoup"\n', "a number is required",
                         "`nb_ecrans` must be typed as a number",
                         "`nb_ecrans` doit être typée comme un nombre"),
    }
    with tempfile.TemporaryDirectory() as dossier:
        for nom, (contenu, attendu, en, fr) in cas.items():
            fichier = Path(dossier) / f"{nom}.tfvars"
            fichier.write_text(contenu, encoding="utf-8")
            proc = terraform("plan", "-input=false", "-no-color", "-lock=false",
                             f"-var-file={PROD}", f"-var-file={fichier}", cwd=joue)
            sortie = proc.stdout + proc.stderr
            assert proc.returncode != 0 and attendu in sortie, message(
                en=f"With `{contenu.strip()}`, the plan must fail: {en}.\n{sortie[-1200:]}",
                fr=f"Avec `{contenu.strip()}`, le plan doit échouer : {fr}.\n{sortie[-1200:]}",
            )


# --------------------------------------------------------------------------
# 4. Les valeurs de prod l'emportent sur celles de l'équipe.
# --------------------------------------------------------------------------
def test_les_valeurs_de_prod_l_emportent(joue: Path) -> None:
    assert (joue / PROD).is_file(), message(
        en=f"`{PROD}` is missing.",
        fr=f"`{PROD}` est absent.",
    )
    equipe = joue / TFVARS_EQUIPE
    assert equipe.is_file() and hashlib.sha256(equipe.read_bytes()).hexdigest() == \
        hashlib.sha256(CONTENU_TFVARS_EQUIPE.encode()).hexdigest(), message(
        en=f"`{TFVARS_EQUIPE}` belongs to the Nantes team: it must stay as it was.",
        fr=f"`{TFVARS_EQUIPE}` appartient à l'équipe de Nantes : il doit rester tel quel.",
    )
    stand = _etat(joue).get("outputs", {}).get("stand", {}).get("value")
    attendu = {"prefixe": PREFIXE_PROD, "ecrans": ECRANS_PROD}
    assert stand == attendu, message(
        en=f"The applied `stand` output is {stand}, {attendu} expected: apply with "
        f"the values of `{PROD}`.",
        fr=f"L'output `stand` appliqué vaut {stand}, {attendu} attendu : appliquez "
        f"avec les valeurs de `{PROD}`.",
    )
    proc = terraform("plan", "-detailed-exitcode", "-input=false", "-no-color",
                     "-lock=false", f"-var-file={PROD}", cwd=joue)
    assert proc.returncode == 0, message(
        en=f"`terraform plan -var-file={PROD} -detailed-exitcode` returns "
        f"{proc.returncode}, 0 expected: what is applied is not the prod configuration.",
        fr=f"`terraform plan -var-file={PROD} -detailed-exitcode` rend "
        f"{proc.returncode}, 0 attendu : ce qui est appliqué n'est pas la configuration de prod.",
    )


# --------------------------------------------------------------------------
# 5. Le jeton sort en output sensible, le stand en output de type objet.
# --------------------------------------------------------------------------
def test_les_outputs_sont_types_et_le_jeton_sensible(joue: Path) -> None:
    proc = terraform("output", "-json", cwd=joue)
    sorties = json.loads(proc.stdout) if proc.returncode == 0 and proc.stdout.strip() else {}
    jeton = sorties.get("jeton", {})
    reel = _ressources_etat(joue).get("random_string.jeton", {}).get("values", {}).get("result")
    assert reel and jeton.get("value") == reel, message(
        en="No `jeton` output carrying the value of `random_string.jeton`.",
        fr="Aucun output `jeton` qui porte la valeur de `random_string.jeton`.",
    )
    assert jeton.get("sensitive") is True, message(
        en="The `jeton` output is not marked `sensitive`: every `plan` and "
        "`apply` prints it in clear.",
        fr="L'output `jeton` n'est pas marqué `sensitive` : chaque `plan` et "
        "chaque `apply` l'affichent en clair.",
    )
    type_stand = sorties.get("stand", {}).get("type")
    attendu = ["object", {"ecrans": "number", "prefixe": "string"}]
    assert type_stand == attendu, message(
        en=f"The `stand` output has type {type_stand}, {attendu} expected.",
        fr=f"L'output `stand` est de type {type_stand}, {attendu} attendu.",
    )


# --------------------------------------------------------------------------
# 6. Le préfixe est calculé une fois, par un local, et il suit les variables.
# --------------------------------------------------------------------------
def test_le_prefixe_est_calcule_une_seule_fois(joue: Path, plan: dict) -> None:
    for fichier in sorted(joue.glob("*.tf")):
        texte = fichier.read_text(encoding="utf-8")
        for nom in NOMS_EN_DUR:
            assert nom not in texte, message(
                en=f"`{fichier.name}` still holds `{nom}` written by hand: the "
                "name comes from the variables.",
                fr=f"`{fichier.name}` porte encore `{nom}` écrit à la main : le nom "
                "vient des variables.",
            )
    config = _ressources_config(plan)
    for adresse, argument in [(a, "filename") for a in FICHIERS] + [("random_pet.theme", "prefix")]:
        refs = _references(config.get(adresse, {}), argument)
        assert any(r.startswith("local.") for r in refs), message(
            en=f"`{adresse}.{argument}` does not use a local value: the prefix is "
            "computed once, in a `locals` block.",
            fr=f"`{adresse}.{argument}` n'utilise aucune valeur locale : le préfixe "
            "se calcule une fois, dans un bloc `locals`.",
        )
    etat = _ressources_etat(joue)
    for adresse in FICHIERS:
        nom = Path(etat.get(adresse, {}).get("values", {}).get("filename", "")).name
        assert nom.startswith(f"{PREFIXE_PROD}-"), message(
            en=f"`{adresse}` writes `{nom or 'nothing'}`, whose name does not start with `{PREFIXE_PROD}-`.",
            fr=f"`{adresse}` écrit `{nom or 'rien'}`, dont le nom ne commence pas par `{PREFIXE_PROD}-`.",
        )
    autre = _plan_json(joue, "-var=evenement=controle-correcteur")
    prevus = {c["address"]: c["change"].get("after") or {} for c in autre.get("resource_changes", [])}
    for adresse in FICHIERS:
        nom = Path(prevus.get(adresse, {}).get("filename", "")).name
        assert nom.startswith("controle-correcteur-2027-"), message(
            en=f"With another event name, `{adresse}` would write `{nom}`: its name "
            "does not follow the variables.",
            fr=f"Avec un autre nom d'événement, `{adresse}` écrirait `{nom}` : son nom "
            "ne suit pas les variables.",
        )


# --------------------------------------------------------------------------
# 7. Un seul depends_on reste : celui qu'aucune référence ne porte.
# --------------------------------------------------------------------------
def test_un_seul_depends_on_reste(plan: dict) -> None:
    dependances = {
        adresse: sorted(r["depends_on"])
        for adresse, r in _ressources_config(plan).items() if r.get("depends_on")
    }
    assert dependances == DEPENDANCE_UTILE, message(
        en=f"Explicit dependencies: {dependances}. Only one must remain: the one "
        "that no reference can carry.",
        fr=f"Dépendances explicites : {dependances}. Une seule doit rester : celle "
        "qu'aucune référence ne peut porter.",
    )
