# Module commun : un montage KV version 2.
variable "chemin" {
  description = "Chemin du montage dans Vault."
  type        = string
}

variable "description" {
  description = "Description affichée par Vault."
  type        = string
  default     = ""
}

resource "vault_mount" "this" {
  path        = var.chemin
  type        = "kv"
  description = var.description
  options = {
    version = "2"
  }
}

output "chemin" {
  description = "Chemin du montage, à passer aux secrets qu'il contient."
  value       = vault_mount.this.path
}
