# Trois sorties, toutes trouées.
#
# La troisième est particulière : elle doit être déclarée sensible. Observez
# ensuite où la valeur est masquée, et où elle ne l'est pas.

output "nom_animal" {
  value = ???
}

output "chemin_rapport" {
  value = ???
}

output "nom_majuscule" {
  value     = ???
  sensitive = ???
}
