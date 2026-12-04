# Le state quitte le fichier par défaut. Son emplacement n'est pas écrit ici :
# il vient d'un fichier passé à `terraform init -backend-config=...`.
terraform {
  backend "local" {}
}
