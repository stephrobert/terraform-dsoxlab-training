"""Ce que l'apprenant lit ne porte ni emoji décoratif ni tiret cadratin, hors des titres.

La règle est écrite dans `CONTRIBUTING.md`, et elle ne tient que si quelque
chose la vérifie : une règle de rédaction sans contrôle dérive au premier lab
écrit vite.

Le tiret cadratin mérite une explication, parce qu'il a l'air inoffensif. Il
arrive tout seul : un assistant en produit par habitude, un copier-coller depuis
une page anglaise en amène, et il se distingue mal d'un tiret ordinaire à la
relecture. Il n'appartient pas à la typographie de ce dépôt, et l'issue #20 le
rappelle à propos d'une simple cellule vide de tableau.

DEUX ADAPTATIONS À CE DÉPÔT, ET ELLES SONT MESURÉES

1. **Les emoji sont tolérés dans `challenge/README*`.** Mesuré le 2026-09-25 :
   174 briefs en portent, comme repères de section (objectif, validation,
   piège). Ce n'est pas une dérive, c'est la convention du gabarit, et la
   changer demanderait de réécrire 174 fichiers pour un gain nul. Partout
   ailleurs, ils sont refusés.

2. **Les flèches `←` et `→` ne sont pas surveillées.** Six README les emploient
   dans des tableaux, avec un sens (une direction, une correspondance), là où un
   pictogramme n'en a pas.

LA DETTE, ET POURQUOI ELLE EST NOMMÉE

33 fichiers portaient un tiret cadratin le jour où ce contrôle a été écrit. Les
corriger à l'aveugle serait risqué : un cadratin se remplace par une virgule,
un deux-points ou rien selon la phrase, et une substitution en masse abîmerait
le texte. Ils sont donc recensés ci-dessous, et la liste ne peut que décroître :
le test refuse aussi qu'un fichier y reste alors qu'il a été corrigé.

    pytest tests/test_style_apprenant.py -v
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
LABS = RACINE / "labs"

#: Plages Unicode des pictogrammes décoratifs. Les flèches (0x2190-0x21FF) en
#: sont volontairement absentes : voir l'adaptation 2 ci-dessus.
PLAGES_EMOJI = [
    (0x1F300, 0x1FAFF),
    (0x2600, 0x27BF),
    (0xFE0F, 0xFE0F),
    (0x2B00, 0x2BFF),
]
EMOJI = re.compile("[" + "".join(f"{chr(a)}-{chr(b)}" for a, b in PLAGES_EMOJI) + "]")

CADRATIN = chr(0x2014)

#: Les briefs, où l'emoji est la convention du dépôt.
TOLERE_LES_EMOJI = ("challenge/README.md", "challenge/README.fr.md")

#: Le cours d'un lab, `README(.fr).md` à côté de son `lab.yaml`, peut porter un
#: emoji dans ses TITRES (🔧 préparation, un par exercice, 🧹 nettoyage,
#: 🎯 challenge), comme les cours des catalogues containers et kubernetes.
#: Décision de Stéphane du 2026-12-01 : les cours terraform suivent ce modèle.
#: Le corps du texte reste sans emoji.
NOMS_DU_COURS = ("README.md", "README.fr.md")


def _est_un_cours(fichier: Path) -> bool:
    return fichier.name in NOMS_DU_COURS and (fichier.parent / "lab.yaml").exists()


def _sans_titres(texte: str) -> str:
    return "\n".join(ligne for ligne in texte.splitlines() if not ligne.startswith("#"))

#: Fichiers portant encore un tiret cadratin, mesurés le 2026-09-25. La liste
#: ne peut que décroître.
DETTE_CADRATIN = {
    "aws/launch-template-autoscaling/challenge/README.fr.md",
    "aws/launch-template-autoscaling/challenge/README.md",
    "aws/provider-aws-first-ec2/README.fr.md",
    "aws/provider-aws-first-ec2/README.md",
    "certifications/associate/mock-004/fixtures/examen/questions.fr.md",
    "certifications/associate/mock-004/fixtures/examen/questions.md",
    "certifications/professional/capstone2-dynamic-config/README.fr.md",
    "certifications/professional/capstone2-dynamic-config/README.md",
    "certifications/professional/capstone4-modules/README.fr.md",
    "certifications/professional/capstone4-modules/README.md",
    "first-infra/clean-destroy/challenge/README.fr.md",
    "first-infra/clean-destroy/challenge/README.md",
    "first-infra/debug-apply/challenge/README.fr.md",
    "first-infra/debug-apply/challenge/README.md",
    "first-infra/first-infrastructure/challenge/README.fr.md",
    "first-infra/first-infrastructure/challenge/README.md",
    "first-infra/variables-outputs/challenge/README.fr.md",
    "first-infra/variables-outputs/challenge/README.md",
    "first-infra/virtual-network/challenge/README.fr.md",
    "first-infra/virtual-network/challenge/README.md",
    "hcp-terraform/hcp-terraform-overview/README.fr.md",
    "hcp-terraform/hcp-terraform-overview/README.md",
    "hcp-terraform/premier-run-distant/README.md",
    "hcp-terraform/premier-run-distant/challenge/README.md",
    "hcp-terraform/projects-teams/README.md",
    "hcp-terraform/projects-teams/challenge/README.md",
    "hcp-terraform/remote-runs/README.md",
    "hcp-terraform/remote-runs/challenge/README.md",
    "hcp-terraform/shared-credentials/README.md",
    "hcp-terraform/shared-credentials/challenge/README.md",
    "hcp-terraform/variable-sets/challenge/README.fr.md",
    "hcp-terraform/variable-sets/challenge/README.md",
}


#: `challenge/work` est le brouillon de l'apprenant : `dsoxlab run` l'écrit,
#: `dsoxlab clean` l'efface, et `.gitignore` l'exclut. Ce qu'on y trouve n'est
#: pas du catalogue — y compris le README que le provider libvirt installe dans
#: `.terraform/`, qui a rendu cette suite rouge sur tout poste ayant joué un lab
#: tout en restant verte en CI, où le répertoire n'existe pas.
def _hors_du_brouillon(fichier: Path) -> bool:
    return "work" not in fichier.parts or "challenge" not in fichier.parts

def _fichiers_lus() -> list[Path]:
    """Tout ce que l'apprenant lit : scénarios, README, briefs, fixtures textuelles."""
    return sorted(f for f in LABS.rglob("*.md") if _hors_du_brouillon(f))


def test_il_y_a_des_textes_a_lire() -> None:
    """Garde-fou : un glob cassé rendrait la suite verte sans rien mesurer."""
    trouves = _fichiers_lus()
    assert len(trouves) > 200, f"Seulement {len(trouves)} fichier(s) .md trouvé(s)."


@pytest.mark.parametrize(
    "fichier", _fichiers_lus(), ids=lambda p: str(p.relative_to(LABS))
)
def test_pas_d_emoji_hors_des_briefs(fichier: Path) -> None:
    rel = str(fichier.relative_to(LABS))
    if rel.endswith(TOLERE_LES_EMOJI):
        pytest.skip("brief : l'emoji y est la convention du dépôt")

    texte = fichier.read_text(encoding="utf-8", errors="ignore")
    lu = _sans_titres(texte) if _est_un_cours(fichier) else texte
    trouves = sorted(set(EMOJI.findall(lu)))
    assert not trouves, (
        f"{rel} porte {len(trouves)} pictogramme(s) : {trouves}\n\n"
        "Ce que l'apprenant lit s'en passe, hors des briefs `challenge/README` "
        "et des titres du cours, où ils servent de repères de section."
    )


@pytest.mark.parametrize(
    "fichier", _fichiers_lus(), ids=lambda p: str(p.relative_to(LABS))
)
def test_pas_de_tiret_cadratin(fichier: Path) -> None:
    rel = str(fichier.relative_to(LABS))
    contenu = fichier.read_text(encoding="utf-8", errors="ignore")
    occurrences = contenu.count(CADRATIN)

    if rel in DETTE_CADRATIN:
        assert occurrences, (
            f"{rel} ne porte plus de tiret cadratin, mais figure encore dans "
            "DETTE_CADRATIN. Retirez-le de la liste, sinon elle ne décroît "
            "jamais et plus personne ne la regarde."
        )
        pytest.skip(f"dette connue : {occurrences} cadratin(s) à reprendre")

    assert not occurrences, (
        f"{rel} porte {occurrences} tiret(s) cadratin.\n\n"
        "Il se distingue mal d'un tiret ordinaire à la relecture et n'appartient "
        "pas à la typographie de ce dépôt. Selon la phrase, il se remplace par "
        "une virgule, un deux-points, ou rien."
    )
