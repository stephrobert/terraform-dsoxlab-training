terraform {
  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
    null = {
      source  = "hashicorp/null"
      version = "~> 3.2"
    }
  }
}

provider "local" {}

provider "local" {
  alias = "archives"
}

resource "random_pet" "theme" {
  prefix = "stand-nantes-2027"
  length = 2
}

resource "random_string" "jeton" {
  length  = 24
  special = false
}

resource "local_file" "affiche" {
  filename = "${path.module}/stand/stand-nantes-2027-affiche.txt"
  content  = "Stand stand-nantes-2027, thème ${random_pet.theme.id}, 3 écrans\n"

  depends_on = [random_pet.theme]
}

resource "local_file" "programme" {
  filename = "${path.module}/stand/stand-nantes-2027-programme.txt"
  content  = "Programme du stand stand-nantes-2027 : 3 écrans, une session par écran\n"
}

resource "local_file" "archive_programme" {
  filename = "${path.module}/archives/stand-nantes-2027-programme.txt"
  content  = local_file.programme.content
}

resource "null_resource" "controle" {
  depends_on = [local_file.programme]

  provisioner "local-exec" {
    command = "test -f stand/*-programme.txt"
  }
}
