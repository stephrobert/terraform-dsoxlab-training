# Le mot de passe de la base de l'application de facturation.
resource "random_password" "base" {
  length  = 24
  special = false
}

# La configuration que l'application lit au démarrage, dans Vault.
resource "vault_kv_secret_v2" "config" {
  mount = "secret"
  name  = "facturation/config"

  data_json = jsonencode({
    mot_de_passe = random_password.base.result
    jeton        = var.jeton_api
  })
}

output "chemin" {
  value = "${vault_kv_secret_v2.config.mount}/${vault_kv_secret_v2.config.name}"
}

output "mot_de_passe" {
  value     = random_password.base.result
  sensitive = true
}
