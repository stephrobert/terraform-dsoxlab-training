provider "vault" {
  address          = "http://127.0.0.1:8200"
  token            = "root"
  skip_child_token = true
}
