locals {
  # Un rôle par position. Ajouter ou retirer un rôle décale tous ceux qui
  # le suivent.
  noms = keys(var.roles)
}

# L'identifiant de la flotte, posé une fois pour toutes.
resource "random_id" "flotte" {
  byte_length = 4
}

# L'identifiant de chaque serveur, gravé dans son nom d'hôte.
resource "random_id" "serveur" {
  count       = length(local.noms)
  byte_length = 3
}

data "cloudinit_config" "role" {
  count         = length(local.noms)
  gzip          = false
  base64_encode = false

  part {
    filename     = "00-commun"
    content_type = "text/cloud-config"
    content      = "#cloud-config\ntimezone: Europe/Paris\nhostname: ${local.noms[count.index]}-${random_id.serveur[count.index].hex}\n"
  }

  part {
    filename     = "10-paquets"
    content_type = "text/cloud-config"
    content      = "#cloud-config\npackages: ${jsonencode(var.roles[local.noms[count.index]].paquets)}\n"
  }
}

resource "local_file" "user_data" {
  count           = length(local.noms)
  filename        = "${path.module}/user-data/${local.noms[count.index]}.cfg"
  content         = data.cloudinit_config.role[count.index].rendered
  file_permission = "0644"
}
