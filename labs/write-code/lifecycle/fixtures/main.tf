# Cette configuration s'applique telle quelle. Elle ne contient volontairement
# aucun bloc `lifecycle` : c'est votre travail de les poser, au bon endroit.
#
# Lancez `terraform init` puis `terraform apply` AVANT toute modification.
# Le constat de départ se fait ensuite avec :
#
#     terraform plan -var 'edition=2'
#
# Vous y verrez l'ordre par défaut : Terraform détruit avant de créer.

data "local_file" "gabarit" {
  filename = "${path.module}/gabarit.txt"
}

# Le nom du fichier applicatif dépend de ce jeton. Faire bouger `edition`
# remplace le pet, donc le nom, donc le fichier.
resource "random_pet" "jeton" {
  length = 2

  keepers = {
    edition = var.edition
  }
}

resource "local_file" "portail" {
  filename = "${path.module}/out/portail-${random_pet.jeton.id}.txt"
  content  = replace(data.local_file.gabarit.content, "{{cible}}", var.cible)
}

# Donnée critique : elle ne doit jamais partir sur un plan de destruction.
resource "local_file" "archive" {
  filename = "${path.module}/out/archive.txt"
  content  = "archive critique"
}

# Le contenu de ce registre bouge sans arrêt et pollue les plans.
# Ses permissions, en revanche, doivent rester sous contrôle.
resource "local_file" "registre" {
  filename        = "${path.module}/out/registre.txt"
  content         = var.message
  file_permission = var.permissions
}

# Ce jalon ne dépend de rien. Il doit pourtant être remplacé
# chaque fois que `edition` change.
resource "local_file" "jalon" {
  filename = "${path.module}/out/jalon.txt"
  content  = "jalon"
}
