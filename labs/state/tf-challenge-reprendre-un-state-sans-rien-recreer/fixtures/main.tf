# Version appliquée de la plateforme, avant la réorganisation. La préparation
# du challenge l'applique, puis la remplace par le code réorganisé.

resource "random_pet" "service" {
  length = 2
}

resource "random_id" "instance" {
  count       = 2
  byte_length = 4
}

resource "local_file" "consigne" {
  filename        = "${path.module}/consigne/astreinte.txt"
  content         = "Astreinte : appeler le poste 4100\n"
  file_permission = "0644"
}

resource "local_file" "archive" {
  filename        = "${path.module}/archive/rapport-2025.txt"
  content         = "Rapport d'exploitation 2025 : 3 incidents, 0 perte de données.\n"
  file_permission = "0644"
}
