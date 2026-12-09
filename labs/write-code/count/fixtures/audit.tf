# L'audit est optionnel : zero instance quand `audit` est faux, une seule
# quand il est vrai. Choisissez le meta-argument qui produit 0 ou 1 instance
# selon le booleen.
resource "local_file" "audit" {
  ??? = var.audit ? 1 : 0

  filename = "${path.module}/audit.txt"
  content  = "genere\n"
}
