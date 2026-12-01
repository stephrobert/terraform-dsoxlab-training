# Find, call and date a provider function

The lesson explains what a provider-defined function is, how to declare the
provider that ships it, and how to prove where it comes from. It relies on the
built-in `terraform` provider and on `hashicorp/local`. This course applies
these gestures to another provider, `hashicorp/time`: read a function's
signature in the schema, call it in the console, and see that a function only
exists from a given provider version onwards.

You work in a scratch directory in your home directory. The challenge is about
other providers and other functions, which you will call on your own at the
end.

Related lesson: [Provider-defined functions](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/provider-defined-functions/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-provider-defined-functions
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. This course uses `jq` to read JSON:

```bash
jq --version
```

```text
jq-1.7
```

The outputs were captured on 1 December 2026 with Terraform 1.17.2, the
`hashicorp/time` provider 0.14.2 (and 0.12.1 in exercise 3) and jq 1.7.

## 🔍 Exercise 1: read a function's signature

Declare the `time` provider and initialise:

```bash
mkdir -p ~/essai-fonctions && cd ~/essai-fonctions
cat > main.tf <<'EOF'
terraform {
  required_providers {
    time = {
      source  = "hashicorp/time"
      version = "~> 0.14"
    }
  }
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform providers schema -json | jq -r '.provider_schemas["registry.terraform.io/hashicorp/time"].functions | keys[]'
```

```text
- Installed hashicorp/time v0.14.2 (signed by HashiCorp)
Terraform has been successfully initialized!
duration_parse
rfc3339_parse
unix_timestamp_parse
```

The provider brings three functions. The schema also says what each one
expects and what it returns:

```bash
terraform providers schema -json | jq -c '.provider_schemas["registry.terraform.io/hashicorp/time"].functions.duration_parse | {summary, parametres: [.parameters[] | {name, type}], retour: .return_type[0]}'
```

```text
{"summary":"Parse a [Go duration string](https://pkg.go.dev/time#ParseDuration) into an object","parametres":[{"name":"duration","type":"string"}],"retour":"object"}
```

`duration_parse` takes a string and returns an object. This is the
documentation of the installed version, read without leaving the terminal.

## ⏱️ Exercise 2: call the functions in the console

A provider function is called `provider::<local name>::<function>`. Split a
date in RFC 3339 format:

```bash
echo 'provider::time::rfc3339_parse("2026-12-01T08:30:00+01:00")' | terraform console
```

```text
{
  "day" = 1
  "hour" = 8
  "iso_week" = 49
  "iso_year" = 2026
  "minute" = 30
  "month" = 12
  "month_name" = "December"
  "second" = 0
  "unix" = 1796110200
  "weekday" = 2
  "weekday_name" = "Tuesday"
  "year" = 2026
  "year_day" = 335
}
```

The week number, the day of the week or the Unix timestamp come out directly.
With the language functions alone, you would have to compute them again. The
returned object reads like any other object:

```bash
echo 'provider::time::duration_parse("1h30m").minutes' | terraform console
echo 'provider::time::rfc3339_parse("01/12/2026")' | terraform console
```

```text
90

Error: Invalid function argument

  on <console-input> line 1:
  (source code not available)

Invalid value for "timestamp" parameter: Error parsing RFC3339 timestamp:
"01/12/2026" is not a valid RFC3339 timestamp.

```

A date in the wrong format is refused by the provider, with a message that
names the faulty parameter.

## 📅 Exercise 3: a function missing from an older version

Narrow the constraint to the 0.12 series, and reinstall:

```bash
sed -i 's/version = "~> 0.14"/version = "~> 0.12.0"/' main.tf
terraform init -input=false -upgrade | grep -E "Installed|successfully"
echo 'provider::time::rfc3339_parse("2026-12-01T08:30:00Z").year' | terraform console
echo 'provider::time::duration_parse("1h30m").minutes' | terraform console
```

```text
- Installed hashicorp/time v0.12.1 (signed by HashiCorp)
Terraform has been successfully initialized!
2026

Error: Unknown provider function

  on <console-input> line 1:
  (source code not available)

The function "duration_parse" is not available from the provider "time".

```

The `init` succeeds, and `rfc3339_parse` works, because it exists since 0.11.0.
`duration_parse` only arrived in 0.13.0: in 0.12.1, Terraform does not know it.
The message does not mention any version, you have to make the link yourself.
The constraint must therefore cover the version that introduced each function
you call:

```bash
sed -i 's/version = "~> 0.12.0"/version = ">= 0.13.0"/' main.tf
terraform init -input=false -upgrade | grep -E "Installed|successfully"
echo 'provider::time::duration_parse("1h30m").minutes' | terraform console
```

```text
- Installed hashicorp/time v0.14.2 (signed by HashiCorp)
Terraform has been successfully initialized!
90
```

When a function arrived is written in the provider's CHANGELOG.

## 🧹 Clean up

Everything these exercises created lives in the scratch directory. Remove it.
The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-fonctions; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-provider-defined-functions
dsoxlab check write-code-provider-defined-functions
```

```text
╭─ Result: write-code-provider-defined-functions ─╮
│  0 / 100 pts                                    │
│  ░░░░░░░░░░░░░░░░░░░░  0/6 tests                │
╰─────────────────────────────────────────────────╯
```

0 out of 6: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: declare the built-in provider under another
local name, set the right version constraints, and carry a value that is
decoded then encoded again all the way to a file.

```bash
dsoxlab run write-code-provider-defined-functions
dsoxlab challenge write-code-provider-defined-functions
```
