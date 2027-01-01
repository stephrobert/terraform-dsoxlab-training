resource "random_pet" "hote" {
  length = 2
}

resource "local_file" "marqueur" {
  filename = "${path.module}/out/marqueur-${random_pet.hote.id}.txt"
  content  = "hote=${random_pet.hote.id}\n"

  # ??? : rendre la permission facultative. Quand var.perm_forcee vaut "" (le
  # defaut), l'argument doit etre OMIS. Une chaine vide n'est pas une omission :
  # le provider la refuse.
  file_permission = ???
}
