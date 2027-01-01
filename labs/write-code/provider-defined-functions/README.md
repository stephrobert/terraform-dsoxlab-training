# Find, call and date a provider function

The lesson explains what a provider-defined function is, how to declare the
provider that carries it, and how to prove where it comes from. It relies on
the built-in `terraform` provider and on `hashicorp/local`. This course applies
these steps to another provider, `hashicorp/time`: read a function's signature
in the schema, call it in the console, call it under a chosen local name, and
see that a function only exists from a given provider version onwards.

You work in a scratch directory in your home directory. The challenge is about
other providers and other functions, which you will call on your own, at the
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

## 🔍 Exercise 1: read a function's signature

Declare the `time` provider and initialize:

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
terraform init -input=false
```

A provider's schema describes its resources, and its functions too. List the
functions of `time`:

```bash
terraform providers schema -json | jq -r '.provider_schemas["registry.terraform.io/hashicorp/time"].functions | keys[]'
```

```text
duration_parse
rfc3339_parse
unix_timestamp_parse
```

The provider brings three functions. The schema also tells what each one
expects. Read the parameters of `duration_parse`:

```bash
terraform providers schema -json | jq '.provider_schemas["registry.terraform.io/hashicorp/time"].functions.duration_parse.parameters'
```

```text
[
  {
    "name": "duration",
    "description": "Go time package duration string to parse",
    "type": "string"
  }
]
```

A single parameter, a string. What the function returns is in the
`return_type` field, at the same level as `parameters`. Adapt the command to
read it. Which attributes will you be able to read on the result?

<details>
<summary>The command and the output</summary>

```bash
terraform providers schema -json | jq '.provider_schemas["registry.terraform.io/hashicorp/time"].functions.duration_parse.return_type'
```

```text
[
  "object",
  {
    "hours": "number",
    "microseconds": "number",
    "milliseconds": "number",
    "minutes": "number",
    "nanoseconds": "number",
    "seconds": "number"
  }
]
```

An object, with a duration expressed in six units. This is the documentation of
the installed version, read without leaving the terminal.

</details>

## ⏱️ Exercise 2: call the functions in the console

A provider function is called `provider::<local name>::<function>`. Open the
console, still in `~/essai-fonctions`, and split a date in RFC 3339 format:

```bash
terraform console
```

```text
> provider::time::rfc3339_parse("2026-12-01T08:30:00+01:00")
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
With the language's functions alone, you would have to compute them again. The
returned object is read like any object. Write the two expressions that give:

- the name of the day of this date;
- the number of minutes in `1h30m`, with `duration_parse`.

<details>
<summary>The expressions and the answers</summary>

```text
> provider::time::rfc3339_parse("2026-12-01T08:30:00+01:00").weekday_name
"Tuesday"
> provider::time::duration_parse("1h30m").minutes
90
```

</details>

Now pass a date in French format. What will the provider do?

```text
> provider::time::rfc3339_parse("01/12/2026")
```

<details>
<summary>The answer</summary>

```text
╷
│ Error: Invalid function argument
│
│   on <console-input> line 1:
│   (source code not available)
│
│ Invalid value for "timestamp" parameter: Error parsing RFC3339 timestamp:
│ "01/12/2026" is not a valid RFC3339 timestamp.
╵
```

The provider refuses, with a message that names the faulty parameter.

</details>

Leave the console with `exit`.

## 🏷️ Exercise 3: the prefix follows the local name

The middle of `provider::<local name>::<function>` is the provider's **local
name**, not its type. Open `main.tf` and rename the `time` key of
`required_providers` to `horloge`, without changing the source. Initialize
again, then replay in the console the call that gave 90 minutes:

```bash
terraform init -input=false
terraform console
```

```text
> provider::time::duration_parse("1h30m").minutes
╷
│ Error: Unknown provider function
│
│   on <console-input> line 1:
│   (source code not available)
│
│ There is no function named "provider::time::duration_parse". Ensure that
│ provider name "time" is declared in this module's required_providers block,
│ and that this provider offers a function named "duration_parse".
╵
```

The installed provider is still `hashicorp/time`, but no local name is called
`time` any more. Fix the call so that it returns 90 again.

<details>
<summary>The call</summary>

```text
> provider::horloge::duration_parse("1h30m").minutes
90
```

</details>

Leave the console. The `provider::` syntax only exists since Terraform 1.8.
You therefore set that minimum with `required_version`, in the `terraform`
block: a binary that is too old then stops on a clear message. To see that
message, add at the top of the `terraform` block a constraint your binary
cannot meet:

```hcl
  required_version = ">= 99.0"
```

```bash
terraform plan -input=false
```

```text
Error: Unsupported Terraform Core version

  on main.tf line 2, in terraform:
   2:   required_version = ">= 99.0"

This configuration does not support Terraform version 1.17.3. To proceed,
either choose another supported Terraform version or update this version
constraint. Version constraints are normally set for good reason, so updating
the constraint may lead to other errors or unexpected behavior.
```

The version shown is your binary's. Replace the constraint with one that
accepts every version from the first one that knows `provider::`, and run the
plan again.

<details>
<summary>The constraint and the output</summary>

The line is `required_version = ">= 1.8"`.

```text
No changes. Your infrastructure matches the configuration.
```

</details>

Finally, put the `horloge` key back to `time` in `main.tf` and run
`terraform init -input=false` again: the rest of the course calls
`provider::time::` again.

## 📅 Exercise 4: a function missing from an older version

In `main.tf`, replace the version constraint of `time` with `"~> 0.12.0"`,
which only accepts the 0.12 series. Reinstall with `-upgrade`, which allows
Terraform to change the version already installed, then read the list of
functions again:

```bash
terraform init -input=false -upgrade
terraform providers schema -json | jq -r '.provider_schemas["registry.terraform.io/hashicorp/time"].functions | keys[]'
```

```text
- Installed hashicorp/time v0.12.1 (signed by HashiCorp)
rfc3339_parse
```

`init` succeeds, but the schema only lists one function now. Before opening the
console, predict what these two calls will give:

```text
> provider::time::rfc3339_parse("2026-12-01T08:30:00Z").year
> provider::time::duration_parse("1h30m").minutes
```

<details>
<summary>The answers</summary>

```text
> provider::time::rfc3339_parse("2026-12-01T08:30:00Z").year
2026
> provider::time::duration_parse("1h30m").minutes
╷
│ Error: Unknown provider function
│
│   on <console-input> line 1:
│   (source code not available)
│
│ The function "duration_parse" is not available from the provider "time".
╵
```

`rfc3339_parse` exists since 0.11.0. `duration_parse` only arrived in 0.13.0:
in 0.12.1, Terraform does not know it. The message does not mention the
version, you have to make the link yourself. A function's arrival date is found
in the provider's CHANGELOG.

</details>

The constraint must therefore cover the version that introduced each function
called. Write in `main.tf` a constraint that accepts `0.13.0` and every later
version. Reinstall with `-upgrade`, check the selected version, then replay
`duration_parse` in the console:

```bash
terraform init -input=false -upgrade
terraform version -json | jq .provider_selections
```

<details>
<summary>The constraint and the output</summary>

The constraint is `">= 0.13.0"`.

```text
{
  "registry.terraform.io/hashicorp/time": "0.14.2"
}
```

In the console, `provider::time::duration_parse("1h30m").minutes` returns `90`
again. Your version may be newer.

</details>

## 🧹 Cleanup

Everything these exercises created is in the scratch directory. Delete it, then
count the scratch directories left:

```bash
cd ~
rm -rf ~/essai-fonctions
ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge's starting files back into `challenge/work`. It asks you to confirm:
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
local name, set the right version constraints, and carry a decoded then
re-encoded value all the way to a file.

```bash
dsoxlab run write-code-provider-defined-functions
dsoxlab challenge write-code-provider-defined-functions
```
