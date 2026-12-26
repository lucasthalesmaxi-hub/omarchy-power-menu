# Contributing to Power Menu

Thanks for helping maintain Power Menu (`blackcode.power-menu`). This fork
(`lucasthalesmaxi-hub/omarchy-power-menu`) is the maintained, canonical home of the plugin. The
original [`cdelcollado/omarchy-power-menu`](https://github.com/cdelcollado/omarchy-power-menu) is a
passive, read-only reference; its changes are reviewed manually and never auto-merged.

Read [`ROADMAP.md`](ROADMAP.md) before picking up work. It is the single source of truth for the
pipeline, task IDs (`PM-###`), branch/commit conventions, Definition of Done and non-goals.

## Quick rules

- Keep the plugin ID `blackcode.power-menu`, the fixed action numbers 1–6 and existing setting
  names backwards compatible. Do not rename them.
- Never run real `lock`, `logout`, `suspend`, `hibernate`, `reboot` or `shutdown` commands in
  tests or automated runs; use the temporary `PATH` stubs already in `tests/test_panel.py`.
- Do not commit personal machine config, credentials, runtime state, build output or
  `~/.config/omarchy/shell.json`.
- Do not restart Hyprland from a task or test. Live smoke tests that need a shell restart require
  explicit confirmation from the user.
- Do not bump `manifest.json` version in feature PRs; versions are bumped at release time and the
  README must gain a matching `## What's new in <version>` section.
- Add new user-facing strings to both `i18n/en.json` and `i18n/pt-BR.json`.
- Keep the compatibility matrix in `README.md` honest: mark only versions actually checked.

## Claiming work

1. Pick a task from `ROADMAP.md` (task IDs are `PM-###`).
2. Open or claim its GitHub issue titled `[PM-###] <short description>` with scope and acceptance
   criteria from the roadmap.
3. Mark it in progress (issue or roadmap) before starting; only one task touching `Panel.qml`
   should be in progress at a time.
4. Branch from up-to-date `main`: `feat/pm-###-short-slug`, `fix/pm-###-short-slug` or
   `docs/pm-###-short-slug`.
5. Use Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `ci:`, `chore:`) and keep one
   logical change per commit/PR.

## Validation checklist

Run from the repository root (or from `~/.config/omarchy/plugins/blackcode.power-menu` for an
installed copy):

```bash
python3 -B tests/test_panel.py
qmllint Panel.qml
omarchy plugin validate .
python3 -m json.tool manifest.json >/dev/null
python3 -m json.tool i18n/en.json >/dev/null
python3 -m json.tool i18n/pt-BR.json >/dev/null
python3 scripts/release_notes.py --version "$(jq -r .version manifest.json)" >/dev/null
```

GitHub Actions runs the same gates on every push and pull request. When the `omarchy` CLI is not
installed on the runner, CI downloads the official `omarchy plugin validate` script from Omarchy
at the pinned supported release (`OMARCHY_VALIDATOR_REF`) and verifies it against
`OMARCHY_VALIDATOR_SHA256` before running it. Keep those two values in sync between
`.github/workflows/tests.yml` and `.github/workflows/release.yml` when the supported Omarchy
version changes.

## Visual smoke checklist

Run this manually (never trigger real `lock`, `logout`, `suspend`, `hibernate`, `reboot` or
`shutdown` actions in automated checks):

1. Open and close the panel from the bar button; verify theme accent recoloring on both icons.
2. Navigate with arrow keys and `j`/`k`, confirm cursor highlight and readable contrast on both a
   dark theme and a light theme (e.g. `catppuccin-latte`).
3. Verify the footer shortcut hint wraps cleanly in `en`, `pt-BR`, `es` and `de` (and stays
   centered with `customActions` 7–9).
4. Verify `showUptime: false` and `showShortcutHint: false` collapse their space completely.
5. Open a confirmation dialog for Logout/Reboot/Shutdown, confirm **Cancel** is preselected and
   held/repeated `Enter` does not confirm, then press `Esc`.
6. Check long action labels elide cleanly before the right-hand shortcut number (and flip properly
   under RTL mirroring).

## Releases

Releases are fully automated from tags:

1. Update `manifest.json` to the new version and add `## What's new in <version>` to `README.md`.
2. Update `ROADMAP.md` statuses and the compatibility matrix if needed.
3. Run the validation checklist and merge to `main`.
4. Create and push an annotated tag `vX.Y.Z`:

   ```bash
   git tag -a vX.Y.Z -m "Power Menu X.Y.Z"
   git push origin vX.Y.Z
   ```

5. The **Release** workflow checks that the tag points to `main`, matches `manifest.json`, has a
   matching README section, and that tests, `qmllint`, JSON validation and
   `omarchy plugin validate` all pass. Only then does it publish the GitHub Release using notes
   extracted from the README section. No manual release steps are needed; if any gate fails, no
   release is published.

## Labels

Use these labels on issues and pull requests:

| Label | Use for |
|---|---|
| `bug` | Broken behavior or regressions |
| `enhancement` | New features, improvements and roadmap tasks |
| `safety` | Confirmation, locking, destructive-action and failure-handling work |
| `i18n` | Translation catalogs, locale fallback and translated text |
| `docs` | README, ROADMAP, CONTRIBUTING and templates |
| `release` | Version bumps, tags, GitHub Releases and CI release automation |

## Fork policy and upstream

- `lucasthalesmaxi-hub/omarchy-power-menu` is the maintained fork and canonical source for
  installs, issues and releases. Install instructions point here only.
- `cdelcollado/omarchy-power-menu` is dormant (last upstream push 2026-11-05) and kept as a passive
  reference. Keep the local `upstream` remote fetch-only:

  ```bash
  git remote add upstream https://github.com/cdelcollado/omarchy-power-menu.git
  git remote set-url --push upstream DISABLED
  git fetch upstream
  git log --oneline upstream/main
  ```

- Upstream changes are reviewed and cherry-picked manually when useful; nothing is auto-merged.
  Do not push to `upstream` or redirect install instructions back to it.
- Compatibility changes for new Omarchy releases are tested here first and recorded in the README
  matrix; upstream is not expected to carry them.
