output "noms_runners" {
  # La liste des id des runners. Un `count` s'expose bien par une expression
  # splat `ressource[*].attribut`.
  value = ???
}

output "chemins_sites" {
  # Une map { cle => chemin } des sites. Attention : le splat ne s'applique
  # PAS a une ressource `for_each` (elle est deja une map) : utilisez une
  # expression `for`.
  value = ???
}

output "audit" {
  # `audit` a 0 ou 1 instance : rendez le chemin unique, ou null s'il est
  # absent. Une fonction dediee reduit une liste de 0 ou 1 element.
  value = ???
}
