# Le service des commandes : son montage, sa configuration, son journal et la
# politique qui lui donne accès aux deux montages.

resource "vault_mount" "commandes" {
  path        = "commandes"
  type        = "kv-v2"
  description = "Secrets du service des commandes"
}

resource "vault_kv_secret_v2" "config" {
  mount = vault_mount.commandes.path
  name  = "config"
  data_json = jsonencode({
    file_attente = "commandes-entrantes"
    delai_s      = "30"
  })
}

resource "vault_mount" "journal" {
  path = "journal"
  type = "kv-v2"
}

resource "vault_policy" "commandes_ecriture" {
  name   = "commandes-ecriture"
  policy = <<-EOT
    path "${vault_mount.commandes.path}/data/*" {
      capabilities = ["create", "update", "read"]
    }
    path "${vault_mount.journal.path}/data/*" {
      capabilities = ["create", "update"]
    }
  EOT
}
