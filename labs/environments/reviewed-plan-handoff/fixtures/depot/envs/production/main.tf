terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "2.9.1"
    }
  }
}

variable "version_service" {
  type    = string
  default = "1.4.0"
}

variable "cle_api" {
  type      = string
  sensitive = true
}

resource "local_file" "config" {
  filename = "${path.module}/../../../deploiement/production/service.conf"
  content  = "version=${var.version_service}\ncle_sha256=${nonsensitive(sha256(var.cle_api))}\n"
}
