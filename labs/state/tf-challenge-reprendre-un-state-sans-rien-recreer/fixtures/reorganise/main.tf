# Code réorganisé de la plateforme. Les noms ont changé, les nœuds sont
# désormais désignés par leur nom, et le rapport 2025 n'est plus géré ici.

# Le nom du service.
resource "random_pet" "nom" {
  length = 2
}

# Les deux nœuds : alpha était le premier, beta le second.
resource "random_id" "noeud" {
  for_each    = toset(["alpha", "beta"])
  byte_length = 4
}

# Le jeton que l'équipe a créé à la main, à prendre en gestion.
resource "random_string" "jeton" {
  length = 20
}

resource "local_file" "consigne" {
  filename        = "${path.module}/consigne/astreinte.txt"
  content         = "Astreinte : appeler le poste 4100\n"
  file_permission = "0644"
}
