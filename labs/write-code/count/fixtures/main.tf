# VERSION PIEGEE, volontairement applicable telle quelle. `local_file.site`
# est indexe par POSITION (count.index) : retirer un site du milieu de la
# liste decale tous les suivants et fait recreer/detruire des objets voisins.
#
# Votre travail : APRES un premier `init` + `apply` (qui pose site[0..2]),
# migrer ce bloc vers `for_each` keye par nom, et ajouter les blocs `moved`
# qui relient chaque ancien index a sa nouvelle cle, pour que la migration
# ne detruise AUCUN objet.
resource "local_file" "site" {
  count    = length(var.sites)
  filename = "${path.module}/out/site-${var.sites[count.index]}.txt"
  content  = "site=${var.sites[count.index]}\n"
}
