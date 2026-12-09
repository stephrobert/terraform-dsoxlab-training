# Les runners sont de vraies copies interchangeables : aucune identite propre,
# on en veut juste `var.runners`. Choisissez le meta-argument qui cree N
# instances identiques indexees par entier.
resource "random_pet" "runner" {
  ??? = var.runners

  length = 2
}
