resource "random_pet" "nom" {
  length = 2
}

resource "local_file" "manifeste" {
  filename = "${var.racine}/manifeste.json"
  content = jsonencode({
    livraison = random_pet.nom.id
  })

  # Ce depends_on est-il utile ? Le content ci-dessus cite-t-il déjà l'amont ?
  depends_on = [random_pet.nom]
}

# Service lent, complet, à ne pas toucher. Il crée le répertoire, attend, puis
# pose le marqueur .pret. Il n'expose aucun attribut exploitable.
resource "terraform_data" "socle" {
  provisioner "local-exec" {
    command = "mkdir -p ${var.racine} && sleep 2 && touch ${var.racine}/.pret"
  }
}

resource "terraform_data" "publication" {
  # Cette ressource échoue à l'apply. Lisez l'erreur : de quoi la commande
  # a-t-elle besoin, qui le produit, et Terraform le sait-il ?
  provisioner "local-exec" {
    command = "test -f ${var.racine}/.pret && cp ${var.racine}/manifeste.json ${var.racine}/publie.json"
  }
}
