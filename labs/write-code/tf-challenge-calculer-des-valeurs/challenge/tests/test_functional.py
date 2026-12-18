"""test_functional.py : write-code/tf-challenge-calculer-des-valeurs

Challenge du module « Écrire du code : calculer ». Six contrôles, un par état :
noms normalisés, sous-réseaux, taille selon l'environnement, valeur de repli,
extrait au format .tfvars, aucune valeur écrite en dur.

Anti-recopie : chaque contrôle compare les outputs APPLIQUÉS (jeu de données
fourni) et ceux d'un PLAN rejoué avec des jeux de données que l'énoncé ne donne
pas, passés par `-var-file`. Des valeurs calculées à la main pour le jeu fourni
échouent donc partout. Les valeurs attendues sont recalculées ici, en Python,
à partir de chaque jeu de données.

Le code n'est lu que pour un fait : l'absence des valeurs du jeu fourni
écrites en dur. Les commentaires sont ignorés : la fixture fournie en porte un
qui cite le service, et un commentaire n'est pas une valeur. La façon de produire l'extrait est libre (D-TF-22) : une
fonction de provider est une piste, pas une exigence.

Au départ, rien n'est initialisé : les six contrôles échouent. La fixture
appliquée telle quelle (valeurs calculées à la main) échoue aussi aux six.
"""

from __future__ import annotations

import ipaddress
import json
import tempfile
from pathlib import Path

import pytest

from conftest import EtapeEnEchec, exiger_workdir, message, terraform, workdir_lab

WORKDIR = workdir_lab(__file__)
LAB_ID = "tf-challenge-calculer-des-valeurs"

REPLI_CONTACT = "equipe-plateforme"
TAILLES = {
    "prod": {"instances": 3, "memoire_mo": 4096},
    "defaut": {"instances": 1, "memoire_mo": 1024},
}

#: Le jeu fourni à l'apprenant, dans `service.auto.tfvars.json`.
FOURNI = {"nom": "  Portail Clients ", "plage": "10.20.0.0/16",
          "environnement": "dev", "contact": "equipe-portail"}
#: Les jeux du correcteur, que l'énoncé ne donne pas.
JEUX = {
    "prod-sans-contact": {"nom": "Facturation Interne Europe ", "plage": "172.18.32.0/20",
                          "environnement": "prod"},
    "recette": {"nom": " Annuaire", "plage": "10.99.0.0/16",
                "environnement": "recette", "contact": "equipe-annuaire"},
}
VALEURS_EN_DUR = ("portail", "10.20.")


def sans_commentaires(code: str) -> str:
    """Le code HCL sans ses commentaires (`#`, `//`, `/* */`), chaînes intactes.

    Un `#` ou un `//` dans une chaîne entre guillemets n'ouvre pas de
    commentaire : la chaîne est recopiée telle quelle.
    """
    sortie: list[str] = []
    i, n = 0, len(code)
    while i < n:
        c = code[i]
        if c == '"':
            fin = i + 1
            while fin < n and code[fin] != '"':
                fin += 2 if code[fin] == "\\" else 1
            sortie.append(code[i:fin + 1])
            i = fin + 1
        elif c == "#" or code.startswith("//", i):
            fin = code.find("\n", i)
            i = n if fin < 0 else fin
        elif code.startswith("/*", i):
            fin = code.find("*/", i + 2)
            i = n if fin < 0 else fin + 2
        else:
            sortie.append(c)
            i += 1
    return "".join(sortie)


def attendu(service: dict) -> dict:
    """Les cinq outputs que l'énoncé décrit, recalculés depuis un jeu de données."""
    nom = service["nom"].strip().lower().replace(" ", "-")
    env = service["environnement"]
    plage = ipaddress.ip_network(service["plage"])
    decoupes = list(plage.subnets(new_prefix=plage.prefixlen + 8))
    cles = {"environnement": env, "service": nom}
    largeur = max(len(c) for c in cles)
    return {
        "noms": {"service": nom, "application": f"{nom}-{env}-app", "base": f"{nom}-{env}-db"},
        "sous_reseaux": {"web": str(decoupes[1]), "app": str(decoupes[2]), "base": str(decoupes[3])},
        "taille": TAILLES["prod"] if env == "prod" else TAILLES["defaut"],
        "contact": service.get("contact") or REPLI_CONTACT,
        "extrait": "".join(f'{c.ljust(largeur)} = "{v}"\n' for c, v in sorted(cles.items())),
    }


@pytest.fixture(scope="module")
def joue() -> Path:
    exiger_workdir(WORKDIR, LAB_ID)
    return WORKDIR


@pytest.fixture(scope="module")
def appliques(joue: Path) -> dict | EtapeEnEchec:
    """Les outputs du state : ceux du jeu fourni, une fois appliqué."""
    proc = terraform("output", "-json", cwd=joue)
    sorties = json.loads(proc.stdout) if proc.returncode == 0 and proc.stdout.strip() else {}
    if not sorties:
        return EtapeEnEchec(message(
            en="No output in the state: the configuration has not been applied.",
            fr="Aucun output dans le state : la configuration n'a pas été appliquée.",
        ))
    return {nom: o.get("value") for nom, o in sorties.items()}


_PLANS: dict[str, dict] = {}


def planifie(cwd: Path, nom: str) -> dict:
    """Les outputs prévus par un plan rejoué avec un jeu du correcteur."""
    if nom in _PLANS:
        return _PLANS[nom]
    with tempfile.TemporaryDirectory() as dossier:
        valeurs = Path(dossier) / f"{nom}.tfvars.json"
        valeurs.write_text(json.dumps({"service": JEUX[nom]}), encoding="utf-8")
        fichier = Path(dossier) / "controle.tfplan"
        proc = terraform("plan", "-input=false", "-no-color", "-lock=false",
                         f"-var-file={valeurs}", f"-out={fichier}", cwd=cwd)
        if proc.returncode != 0:
            raise EtapeEnEchec(message(
                en=f"With another service ({JEUX[nom]}), `terraform plan` fails.\n"
                f"{proc.stderr[-1500:]}",
                fr=f"Avec un autre service ({JEUX[nom]}), `terraform plan` échoue.\n"
                f"{proc.stderr[-1500:]}",
            ))
        show = terraform("show", "-json", str(fichier), cwd=cwd)
        show.check_returncode()
    sorties = json.loads(show.stdout).get("planned_values", {}).get("outputs", {})
    _PLANS[nom] = {n: o.get("value") for n, o in sorties.items()}
    return _PLANS[nom]


def comparer(output: str, obtenu: object, service: dict, origine_en: str, origine_fr: str) -> None:
    voulu = attendu(service)[output]
    assert obtenu == voulu, message(
        en=f"`{output}` {origine_en}: {obtenu!r}, {voulu!r} expected.",
        fr=f"`{output}` {origine_fr} : {obtenu!r}, {voulu!r} attendu.",
    )


def controler(output: str, joue: Path, appliques: dict, jeux: tuple[str, ...]) -> None:
    comparer(output, appliques.get(output), FOURNI,
             "applied with the data provided", "appliqué avec le jeu fourni")
    for nom in jeux:
        comparer(output, planifie(joue, nom).get(output), JEUX[nom],
                 f"planned with another service ({JEUX[nom]})",
                 f"prévu avec un autre service ({JEUX[nom]})")


# --------------------------------------------------------------------------
# 1. Les noms sont normalisés.
# --------------------------------------------------------------------------
def test_les_noms_sont_normalises(joue: Path, appliques: dict) -> None:
    controler("noms", joue, appliques, ("prod-sans-contact",))


# --------------------------------------------------------------------------
# 2. Les trois sous-réseaux découpent la plage.
# --------------------------------------------------------------------------
def test_les_sous_reseaux_decoupent_la_plage(joue: Path, appliques: dict) -> None:
    controler("sous_reseaux", joue, appliques, ("prod-sans-contact",))


# --------------------------------------------------------------------------
# 3. La taille suit l'environnement, en dev, en recette et en prod.
# --------------------------------------------------------------------------
def test_la_taille_suit_l_environnement(joue: Path, appliques: dict) -> None:
    controler("taille", joue, appliques, ("prod-sans-contact", "recette"))


# --------------------------------------------------------------------------
# 4. Sans contact, l'output prend la valeur de repli.
# --------------------------------------------------------------------------
def test_le_contact_a_une_valeur_de_repli(joue: Path, appliques: dict) -> None:
    controler("contact", joue, appliques, ("prod-sans-contact", "recette"))


# --------------------------------------------------------------------------
# 5. L'extrait au format .tfvars suit le service. Le nom du test est gardé
#    tel quel ; la fonction de provider n'est plus exigée (D-TF-22).
# --------------------------------------------------------------------------
def test_l_extrait_vient_d_une_fonction_de_provider(joue: Path, appliques: dict) -> None:
    controler("extrait", joue, appliques, ("prod-sans-contact",))


# --------------------------------------------------------------------------
# 6. Aucune valeur n'est écrite en dur : un autre service, tout suit.
# --------------------------------------------------------------------------
def test_aucune_valeur_n_est_ecrite_en_dur(joue: Path) -> None:
    for fichier in sorted(joue.glob("*.tf")):
        texte = sans_commentaires(fichier.read_text(encoding="utf-8")).lower()
        for valeur in VALEURS_EN_DUR:
            assert valeur not in texte, message(
                en=f"`{fichier.name}` still holds `{valeur}`, a value of the "
                "service written by hand.",
                fr=f"`{fichier.name}` porte encore `{valeur}`, une valeur du service "
                "écrite à la main.",
            )
    prevus = planifie(joue, "recette")
    voulu = attendu(JEUX["recette"])
    assert prevus == voulu, message(
        en=f"With another service ({JEUX['recette']}), the outputs do not all "
        f"follow.\nPlanned: {prevus}\nExpected: {voulu}",
        fr=f"Avec un autre service ({JEUX['recette']}), les outputs ne suivent "
        f"pas tous.\nPrévus : {prevus}\nAttendus : {voulu}",
    )
