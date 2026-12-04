# Le montage des archives comptables, géré par Terraform depuis le début.
# Il porte des rapports écrits par une autre équipe : le recréer les efface.
resource "vault_mount" "archives" {
  path        = "archives"
  type        = "kv"
  description = "Archives comptables"
  options = {
    version = "2"
  }
}
