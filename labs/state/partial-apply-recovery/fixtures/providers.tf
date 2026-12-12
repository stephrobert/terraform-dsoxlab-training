# Le provider vise le serveur Vault de développement démarré par dsoxlab.
# Jeton racine `root` du mode dev, adresse locale. Rien à modifier ici.
provider "vault" {
  address          = "http://127.0.0.1:8200"
  token            = "root"
  skip_child_token = true
}
