terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "2.9.1"
    }
  }
}

variable "message" {
  type    = string
  default = "bonjour"
}

variable "jeton_demo" {
  type      = string
  sensitive = true
}

resource "local_file" "accueil" {
  filename = "${path.module}/../../../deploiement/alpha/accueil.txt"
  content  = "${var.message}\njeton_sha256=${nonsensitive(sha256(var.jeton_demo))}\n"
}
