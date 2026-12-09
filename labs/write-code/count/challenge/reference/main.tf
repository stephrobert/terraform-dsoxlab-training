# Version count d'origine de `local_file.site`, figee. Le test de migration
# l'applique pour reconstituer l'etat AVANT (site[0], [1], [2]), puis superpose
# la configuration migree de l'apprenant pour prouver que les blocs `moved`
# rendent la migration non destructrice. Ne pas modifier.
resource "local_file" "site" {
  count    = length(var.sites)
  filename = "${path.module}/out/site-${var.sites[count.index]}.txt"
  content  = "site=${var.sites[count.index]}\n"
}
