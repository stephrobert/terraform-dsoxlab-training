# Calculé à la main pour le portail clients, en dev. À refaire à chaque
# nouveau service.

output "noms" {
  value = {
    service     = "portail-clients"
    application = "portail-clients-dev-app"
    base        = "portail-clients-dev-db"
  }
}

output "sous_reseaux" {
  value = {
    web  = "10.20.1.0/24"
    app  = "10.20.2.0/24"
    base = "10.20.3.0/24"
  }
}

output "taille" {
  value = {
    instances  = 1
    memoire_mo = 1024
  }
}

output "contact" {
  value = "equipe-portail"
}
