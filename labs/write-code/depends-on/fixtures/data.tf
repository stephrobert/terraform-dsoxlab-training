data "local_file" "publie" {
  # Ce chemin est littéral. Quand le fichier existe-t-il ?
  filename = "${var.racine}/publie.json"
}
