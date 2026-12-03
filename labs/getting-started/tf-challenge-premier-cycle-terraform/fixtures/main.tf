terraform {
required_providers {
    local = {
  source = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

data "local_file" "equipe" {
filename = "${path.module}/equipe.txt"
}

resource "random_pet" "nom" {
  length    = 2
     prefix = "atelier"
}

resource "random_integer" "port" {
  min=8000
  max=8999
}

resource "local_file" "fiche" {
  filename = "${path.module}/sortie/fiche.txt"
  content = "projet: ${random_pet.nom.idd}\nport: ${random_integer.port.result}\n${data.local_file.equipe.content}"
}

output "nom_projet" {
value = random_pet.nom.id
}
