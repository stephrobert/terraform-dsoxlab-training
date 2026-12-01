# Changelog

**Language:** [English](./CHANGELOG.md) · [Français](./CHANGELOG.fr.md)

All notable changes to this project are recorded in this file. The format is
based on [Keep a Changelog](https://keepachangelog.com/).

This repository is a **content catalog**, not a library: it is not versioned and
publishes no releases. The entries below date changes to the catalog, and the
unit that matters is the lab.

## [Unreleased]

### Fixed

- A step Terraform refuses (`init`, `plan`, `apply`, `show`) now fails the
  tests that depend on it, with the message that names it. It used to stop the
  fixture, and dsoxlab then showed every criterion of the lab "not evaluated",
  so a learner with a mistake in their configuration saw a blocked lab. The
  pattern lives in `conftest.py` (`EtapeEnEchec`): a fixture returns the
  failure instead of raising it. Reworked so far: `modules-create-modules`,
  `modules-module-anti-patterns`, `modules-test-module`,
  `getting-started-terraform-overview`, `getting-started-install-terraform`,
  `write-code-conditionals`, `write-code-count`, `write-code-expressions`,
  `state-understand-state`, `environments-organize-terraform-repo`,
  `write-code-sensitive-data-vault-secrets`, the five other `modules-*` labs,
  the eight `state-*` labs, `getting-started-cli-terraform`,
  `getting-started-declarative-vs-imperative` and
  `getting-started-terraform-vs-opentofu`, and the twenty other
  `write-code-*` labs, the six `environments-*` labs, the nine
  `hcp-terraform-*` labs, `getting-started-providers-resources-data-sources`
  and `getting-started-terraform-project-structure`, and the seven
  certification exams (`certifications-*`), the six `aws-*` labs and the six
  `first-infra-*` labs. Every lab concerned is reworked.
  `tests/test_etape_en_echec_nommee.py` refuses any new fixture that calls `pytest.fail` **or contains an `assert`** (a
  failing assert in a fixture is the same setup error), and plays each
  reworked lab against a fake `terraform` that refuses everything: no error
  allowed.
- `modules-module-anti-patterns`: at the starting point, two tests showed a
  raw `'module_calls'` (a `KeyError`) instead of a message. They now say
  that the project calls no module yet.

- `state-backends`: a correct solution passed the first `dsoxlab check`, then
  blocked every later one. The test renamed `backend.tf` in `challenge/work`
  and migrated in place, so the next `init` hit "Backend configuration
  changed", and a failure could leave `backend.tf` renamed to
  `backend.tf.aside`. The test now plays the migration in a temporary copy and
  never modifies `challenge/work`. A failing step (`init`, `apply`, migration)
  is now a test failure that names the step, no longer a fixture error shown
  as "not evaluated" with no message. `test_config_partielle` no longer
  depends on the migration. `tests/test_state_backends_rejouable.py` guards
  this with a fake `terraform`, so it runs in CI.
- `terraform-state-mv`: a correct solution failed the second `check`. The
  teardown destroyed the resources in the workdir; the next apply recreated
  them with fresh values, and the test concluded the learner had recreated
  them instead of moving them. That teardown is removed: `dsoxlab clean`
  already removes the workdir.
- `scripts/verify-solutions.py` plays every suite twice on the same
  directory, as `dsoxlab check` does, and reports "NON REJOUABLE" for a suite
  that goes green then red. A single run could see neither defect above.
- `premier-run-distant`: a correct solution failed the second `check`. The
  test deleted the HCP Terraform project and workspace after every check, so
  a learner who fixed a mistake had to provision everything again. The tests
  now destroy nothing. Tidying up moves to the lab's `cleanup.yaml`, which
  `dsoxlab clean` and `reset` run: a destroy in `application/` first, which
  empties the workspace, then in `plateforme/`. If the first fails, the second
  does not run. `scripts/verify-solutions.py` runs a lab's `cleanup.yaml`
  before deleting its temporary directory.
- `capstone4-modules`: a correct solution failed when the workdir lived
  outside the lab (`LAB_WORKDIR`, `verify-solutions.py`): the test looked for
  the reference state next to the workdir. It now looks for it from the test
  file.

### Changed

- The README no longer copies the dsoxlab engine documentation (contract,
  lab life cycle): it links to the pages where the engine documents itself
  (dsoxlab#201). CONTRIBUTING no longer says no lab carries a `setup.yaml`:
  the three level exams do, and the engine plays them on the local machine.
  The README no longer counts "one lab out of 88" for the HCP token, a count
  that had drifted (the catalog has 91 labs).

## [0.2.2] - 2026-10-23

### Added

- A verdict can no longer be committed together with what it measures. The
  `verdicts-et-commun-separes` hook refuses a commit carrying
  `validation-labs.json` alongside anything the cycle plays:
  `challenge/tests/`, `setup.yaml`, `cleanup.yaml`, `lab.yaml` of any lab, and
  the shared tooling. It is itself tested, in both directions, by a hook of its
  own.

  This closes a case **no measurement can catch afterwards**. The staleness of
  a verdict used to be judged by comparing DATES, and that comparison was wrong
  in both directions on 2026-10-22: a correction committed together with the
  verdicts it invalidated passed as healthy, and labs re-attested on a branch
  came back "to be re-attested" after their squash merge, their content
  unchanged. When a squashed pull request touches a test *after* its campaign,
  the single commit carries both and the squash has destroyed what told them
  apart. It cannot be observed, so it is prevented.

  The statement stays allowed next to a verdict: it is not played by the cycle,
  and forbidding it would demand a campaign for a typo.

### Fixed

- `pipelineMustNotLeakSecretsInConfig` is removed from `.plumber.yaml`, where
  it was declared twice. Plumber dropped that control and answers "was removed
  and is now ignored: secret detection is no longer part of Plumber; remove
  this block". Keeping it suggested that secret detection was covered here. It
  is not, and `detect-private-key` is what comes closest, as a hook.

## [0.2.1] - 2026-10-19

### Changed

- **Every `doc_url` now points at `www.stephane-robert.info`.** The site moved
  from `blog.` to `www.`, and the old host redirects with a 301 to the same
  path. Nothing was broken: `validate-structure --check-urls` follows
  redirections, and this catalogue was green before a single line changed. The
  migration is housekeeping, not repair: a `doc_url` should point at the page
  rather than depend on a redirection that will be removed one day.

  The paths are identical between the two hosts, so only the host changed. The
  359 `doc_url` the catalogues declare were looked up in the site's own
  repository, offline: all of them exist there, including twenty-three pages
  the old host answered with a 404.

## [0.2.0] - 2026-10-17

### Changed

- **The validator reads the contract, not the terminal panel.**
  `scripts/valider-labs.py` parsed the score out of what `dsoxlab check`
  *displays*. That panel is interface: it changed in dsoxlab 0.4.0 and the
  regex stopped finding anything. It now reads `check --json`, which carries a
  `schema`, and the reading lives in `scripts/verdict_check.py`, **identical in
  all twelve catalogs**.

- **Three verdicts, not two.** A run where every collected test skipped
  measured nothing: it is **SKIP**, neither green nor red, and it stays to be
  measured. Painting it red would accuse the lab of what is missing from the
  machine. `--check` therefore exits `10` in that case, against `1` for a RED,
  mirroring `dsoxlab doctor --strict` where 9 is repaired and 10 is remeasured.

- **The README takes the reference structure** shared by the twelve catalogs:
  fourteen sections, in both languages. Seven of them describe dsoxlab rather
  than the subject, and are therefore identical everywhere.

### Requires

- **dsoxlab 0.4.1 or later**, which introduced the `status` field of
  `check --json`. Without it the validator refuses to conclude rather than
  guessing.

## [0.1.1] - 2026-10-14

### Changed

- Eighteen verdicts replayed with dsoxlab 0.3.5.
- The release procedure re-attests labs modified since their verdict.

### Fixed

- Five GitHub actions brought up to date.

## [0.1.0] - 2026-10-09

### Added

- **The `hcp-terraform` section is complete**: seven labs playable with no
  account, plus an eighth, optional one that crosses the boundary. Each was
  proven in both directions and deliberately degraded to check that it
  discriminates.
  - `hcp-terraform-overview` plays a run in two steps with saved plans, which
    reproduces a remote run's plan/apply split locally. Three measured refusals
    give it its meaning: a replayed plan is stale, a variable cannot be changed
    at apply time, and a plan with no changes is not applyable.
  - `hcp-workspaces` establishes that `terraform validate` answers "Success" on
    two faults that make `init` fail.
  - `remote-runs` has you analyse the JSON stream of a run that **failed
    midway**: the only summary the stream then carries is the plan's, which
    announces more than actually happened.
  - `shared-credentials` measures that `sensitive` protects the display and
    leaves the value in clear text in the state.
  - `projects-teams` has you write the permission rule, which keeps the most
    permissive level rather than the most specific one.
  - `premier-run-distant` provisions HCP Terraform with the `tfe` provider, then
    has a real remote run execute. It is the only lab requiring an account;
    without a token its tests skip instead of failing.
- **A guide to the HCP Terraform token**, `docs/hcp-token.md` and its
  translation: creating the token, the three possible locations with their
  measured priority, and the mix-up with the GitHub App OAuth token, which sits
  on the same page and yields a `401` indistinguishable from a revocation.
- **`scripts/diagnostic-jeton-hcp.py`**, which says which location wins, flags
  ignored tokens, checks the token's shape before calling the API, and never
  prints a token's value.
- **`tests/test_aucun_jeton_versionne.py`**, which rejects an API token, an AWS
  key or a filled-in `credentials` block entering the repository. It reads file
  contents, where a `.gitignore` only protects the paths someone thought to
  name.
- **Repository governance**: `LICENSE` (CC BY 4.0), `CONTRIBUTING`,
  `CODE_OF_CONDUCT`, `SECURITY` and this changelog, in English and French.

### Changed

- **Local steering files are excluded by the repository itself.** `.claude/` and
  `todo/` were only ignored by the author's machine-wide `.gitignore`: on
  another machine, a `git add -A` would have published them.

## 2026-09-20

### Added

- The first labs of the `getting-started` section, written one by one from
  scenarios that had no tests.
- Pre-commit hooks, green across the whole repository: hard stop on secrets and
  private keys, and a check that solutions stay encrypted.
- An issue form, so that `dsoxlab support --issue` arrives pre-filled.

### Fixed

- `runtime.fixtures`, forgotten twice: without that list the work directory
  stays empty and the lab measures nothing.
- A false negative caught by the full cycle, on `terraform-vs-opentofu`.

## 2026-08-21

### Added

- First commit: 87 labs, their scenarios and their order in `meta.yml`.

[Unreleased]: https://github.com/stephrobert/terraform-dsoxlab-training/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/stephrobert/terraform-dsoxlab-training/releases/tag/v0.1.1
[0.1.0]: https://github.com/stephrobert/terraform-dsoxlab-training/releases/tag/v0.1.0
