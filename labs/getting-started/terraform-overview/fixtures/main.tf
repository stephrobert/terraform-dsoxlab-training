# Trois déclarations, trois trous. Remplacez chaque ??? .
#
# Le point du lab n'est pas d'écrire du HCL : c'est de comprendre ce que
# Terraform garde en mémoire, et ce qu'il ignore.

# Un nom généré par le provider. Deux mots séparés par un tiret.
resource "random_pet" "nom" {
  length    = ???
  separator = "-"
}

# Le rapport écrit sur le disque. Son contenu doit être CONSTRUIT à partir de
# l'identifiant produit ci-dessus, jamais recopié à la main : c'est cette
# référence qui crée la dépendance entre les deux ressources.
resource "local_file" "rapport" {
  content  = ???
  filename = ???
}

# Une donnée seulement LUE. Elle ne crée rien, ne détruit rien, et n'a pas le
# même statut dans le state qu'une ressource gérée.
data "local_file" "inventaire" {
  filename = ???
}
