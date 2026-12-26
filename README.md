# Power Menu for Omarchy

![Power Menu: lock, suspend, reboot or shut down from the Omarchy bar](preview.png)

A power button for the Omarchy bar. Click it to open a popup with the system uptime in the header and these actions:

| # | Action    | Command                   |
|---|-----------|---------------------------|
| 1 | Lock      | `omarchy-system-lock`     |
| 2 | Logout    | `omarchy system logout`   |
| 3 | Suspend   | `systemctl suspend`       |
| 4 | Hibernate | `systemctl hibernate`     |
| 5 | Reboot    | `omarchy system reboot`   |
| 6 | Shutdown  | `omarchy system shutdown` |

- **Suspend** is hidden when you've turned suspend off in Omarchy (`omarchy-toggle-enabled suspend-off`) or system sleep is disabled (`omarchy-sleep-disabled`).
- **Hibernate** only shows when hibernation is set up (`omarchy-hibernation-available`) and system sleep is enabled.
- Both stay hidden (and cannot be picked, not even by number key) on the first open, or after a failed check, until the availability check has finished. Once a check has succeeded its cached answer shows immediately and the check re-runs in the background every time the menu opens, so the rows don't pop in after it opens. Each helper is bounded by `probeTimeoutMs` (default `2000` ms, clamped to `300-10000`), so a hung command cannot keep them hidden forever.
- While the menu stays open, the uptime label refreshes every 60 seconds; the timer stops as soon as the menu closes, so nothing runs in the background.
- **Logout**, **Reboot** and **Shutdown** ask for confirmation by default (the
  `confirm` setting can require confirmation for any action, or turn it off).
  In the dialog, `Left`/`Right`/`Tab` switch buttons, `Enter` picks the
  highlighted one (Cancel is highlighted by default, so the action needs a
  deliberate move) and `Esc` cancels. Held or auto-repeating keys, and an Enter
  pressed within a moment of the dialog opening, are ignored: confirm with a
  fresh key press.
- Keyboard: the first arrow, `j`/`k` or `Enter` press only shows the cursor.
  After that, arrows or `j`/`k` move, `Enter` selects and `Esc` closes.
  `Tab` switches to the next bar panel. A small translated hint at the bottom
  of the panel reminds you of the keys.
- Accessibility: the bar button and every action row expose accessible names
  and descriptions (including each action's shortcut number).
- The number keys pick an action directly by its fixed number (`1` Lock, `2`
  Logout, `3` Suspend, `4` Hibernate, `5` Reboot, `6` Shutdown). Hiding Suspend
  or Hibernate leaves its number unused instead of renumbering the rows. A
  number key runs the action at once, or opens the confirmation for the three
  above.
- Any action (built-in or custom) can be hidden with the `disabledActions` setting (see Settings); hidden actions leave their number unused.
- Up to 3 opt-in custom actions can be added with `customActions`, assigned fixed keys `7`–`9` (see Settings). The footer shortcut hint updates dynamically to reflect the visible action range (for example `1-6`, `1-8` or `1-9`).
- The button allows only one instance on the bar.

## Compatibility

| Omarchy | Status | Verified / notes |
|---|---|---|
| 4.5.x | Supported | Verified on 4.5.0-3: manifest validation, every Omarchy component, command and bar interface it uses, and a live run on the bar. |
| 4.6.x | Supported | Verified on 4.6.3 (2026-12-24): same checklist, including `omarchy plugin validate` and the static, stubbed-shell and generated-command tests (`python3 -B tests/test_panel.py`). |
| 4.7.x | Pending verification | Not released as of 2026-12-26 (the upstream `4.7.0` milestone is still open). No known breaking interface change for this widget; re-run the validation checklist on the first 4.7 release/RC and update this row. |

The widget relies only on Omarchy 4.5+ interfaces: `omarchy-system-lock`,
`omarchy system logout|reboot|shutdown` (with the older `omarchy-system-*` fallback),
`omarchy-toggle-enabled`, `omarchy-sleep-disabled`, `omarchy-hibernation-available`,
`omarchy bar move`, and the bar-widget QML API.

## Maintenance

This repository is the maintained fork and canonical source for the plugin. The original
[cdelcollado/omarchy-power-menu](https://github.com/cdelcollado/omarchy-power-menu) is dormant
(last upstream push 2026-11-05) and kept as a passive, read-only reference: upstream changes are
reviewed manually and never auto-merged. The plugin ID `blackcode.power-menu`, the fixed action
numbers 1–6 and existing setting names remain unchanged.

- [`ROADMAP.md`](ROADMAP.md) — roadmap, task pipeline, release checklist and maintenance playbook.
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — contribution workflow, validation checklist, visual smoke checklist, labels and
  fork policy.
- Releases are automated: pushing a `v*` tag runs all gates and publishes the GitHub Release with
  notes extracted from this README.

## What's new in 1.5.0

Polish, localization and accessibility improvements:

- **UI visibility settings:** added `showUptime` (default `true`; also pauses the 60-second uptime timer when `false`) and `showShortcutHint` (default `true`). Hidden elements collapse and occupy no space.
- **More locales:** added Spanish (`i18n/es.json`, also serving as base fallback for `es-MX`) and German (`i18n/de.json`) alongside English and Brazilian Portuguese. CI validates every catalog under `i18n/`.
- **Accessibility & RTL polish:** decorative icons and shortcut numbers are marked `Accessible.ignored: true`, long action labels now elide cleanly before the shortcut number, and secondary text uses alpha-based contrast (`Qt.alpha`) that holds up on both dark and light themes.
- **Responsive footer & visual smoke checklist:** improved line height for wrapped hints and added a manual visual smoke checklist in `CONTRIBUTING.md`.

## What's new in 1.4.0

Added safe personalization while keeping built-in actions 1–6 fixed and backwards compatible:

- **`customActions` (keys 7–9):** define up to 3 extra actions (`key`, `label`, `icon`, `command`, `confirm`). Reserved built-in keys, duplicates and malformed entries are rejected.
- **Full safety integration:** custom actions work with `disabledActions`, `confirm` (defaulting to each action's own `confirm` boolean), `withFailureNotice` quoting, keyboard/mouse activation and `Text.PlainText` rendering (no markup interpretation).
- **Dynamic shortcut hint:** the footer hint now adapts to the visible action range (e.g. `1-6`, `1-8`, `1-9`) and falls back gracefully when all actions are hidden.
- **Settings schema discovery:** Omarchy 4.6.3's `schemaVersion: 1` manifest does not support a settings form schema for `bar-widget` plugins; configuration stays on `omarchy bar set`.

## What's new in 1.3.1

Hardened operational edge cases:

- **Lock verification fallback:** if `omarchy-shell lock isLocked` is unavailable, exits non-zero or returns an unexpected answer, Lock trusts `omarchy-system-lock`'s exit status instead of always reporting failure. When the query works, it still polls for `"true"` for about 3 seconds and fails if the screen never locks.
- **Configurable `probeTimeoutMs`:** availability helpers now use `probeTimeoutMs` (default `2000`, clamped to 300-10000 ms; non-numeric values fall back to `2000`).
- **Live uptime refresh:** the header uptime updates every 60 seconds while the panel is open and stops its timer on close.
- **Safer settings normalization & probe concurrency:** action key lists (`confirm`, `disabledActions`) now share one normalizer that trims, lower-cases, de-duplicates and ignores empty/non-string entries. Stale probe output can no longer overwrite a newer run, and a failed re-probe clears cached availability safely.

## What's new in 1.3.0

Releases are now automated: pushing a `v*` tag runs the test suite, `qmllint`,
`omarchy plugin validate`, JSON validation and the tag × `manifest.json` × README
release-notes checks, then publishes the GitHub Release with notes extracted from this README.
Added `ROADMAP.md`, `CONTRIBUTING.md`, the Omarchy 4.5/4.6/4.7 compatibility matrix, issue and
pull-request templates, and the `safety`, `i18n`, `docs` and `release` labels. The plugin ID
`blackcode.power-menu`, action numbers 1–6 and existing setting names are unchanged; upstream
remains a passive, read-only reference.

## What's new in 1.2.7

The `confirm` setting now also accepts a JSON list of action keys to confirm only those actions, for example `["shutdown"]` (while `true` keeps the default logout/reboot/shutdown trio and `false` disables confirmation). The new `armDelayMs` setting (default `300`, clamped to 0-5000 ms) controls how long the confirmation dialog ignores Enter before a fresh press can confirm.

## What's new in 1.2.6

The availability probe is now resilient: each helper check is bounded by `timeout 2`, so a hanging `omarchy-sleep-disabled`, `omarchy-toggle-enabled` or `omarchy-hibernation-available` can no longer keep Suspend and Hibernate hidden forever. The last known availability is cached and shown immediately while the probe re-runs in the background on every open, avoiding the rows popping into the open menu; a failed probe still falls back to hiding them.

## What's new in 1.2.5

The menu now shows a translated keyboard shortcut hint at the bottom, and the bar button and action rows expose accessible names and descriptions (each row also describes its shortcut number).

## What's new in 1.2.4

The new `disabledActions` setting hides any actions you don't want in the menu, for example `["hibernate", "shutdown"]`. Hidden actions keep their fixed number unused and cannot be triggered by mouse or number key.

## What's new in 1.2.3

The icon now follows the active theme's accent color instead of using a baked-in gradient.
Suspend and Hibernate match the built-in Omarchy menu: both are hidden while system sleep is disabled (`omarchy-sleep-disabled`), and Hibernate still requires hibernation to be set up.
Action numbers are fixed (1 Lock, 2 Logout, 3 Suspend, 4 Hibernate, 5 Reboot, 6 Shutdown), so hiding Suspend or Hibernate no longer renumbers the rows. Number keys accept only a single digit 1-9.

## What's new in 1.2.2

The confirmation dialog now starts on Cancel and ignores key auto-repeat and the Enter that opened it, so holding Enter can no longer log out, reboot or shut down.
Lock now checks the shell's real lock state (`omarchy-shell lock isLocked`) because `omarchy-system-lock` exits 0 even when the lock request failed; a lock that did not take raises the failure notification.
Suspend and Hibernate stay hidden until the availability check has finished, and it re-runs on every open.

## What's new in 1.2.1

Omarchy 4.5: Logout, Reboot and Shutdown now run `omarchy system logout|reboot|shutdown` (4.5 removed `omarchy-system-logout` and friends); older Omarchy versions keep working.
A failed action now raises a desktop notification, the confirm dialog gets keyboard focus reliably, and pinning looks at every bar section Omarchy 4.5 has.

## Requirements

- Omarchy 4.5+ (the Quickshell-based `omarchy-shell` bar); verified on 4.5 and 4.6, with 4.7 pending verification (see [Compatibility](#compatibility))
- Nothing else to install: it uses Omarchy's `omarchy-system-lock` and `omarchy system logout|reboot|shutdown` (Omarchy 4.5; on older versions it falls back to `omarchy-system-logout` and friends), `systemctl`
  and the Nerd Font icons that ship with Omarchy

## Install

```bash
omarchy plugin add https://github.com/lucasthalesmaxi-hub/omarchy-power-menu.git --enable
```

That's all. The button lands at the far right edge of the bar and stays there:
widgets you add later go to its left. No settings to edit. To put it somewhere
else, turn pinning off first (see Settings) and then use `omarchy bar move`.

This is a maintained fork of [Power Menu](https://github.com/cdelcollado/omarchy-power-menu); see [Maintenance](#maintenance) for the fork policy, [`ROADMAP.md`](ROADMAP.md) for planned work and [`CONTRIBUTING.md`](CONTRIBUTING.md) for the validation checklist. It includes upstream's Omarchy 4.5 fix (`omarchy system logout|reboot|shutdown`) and keeps the older-command fallback, so it works on older Omarchy releases too.

## If an action fails

Logout, reboot, shutdown and the others run detached, so the panel closes right away. When the
command fails you now get a critical desktop notification ("Logout failed"), if `notify-send` is
installed. For Lock, "fails" includes the screen not actually being locked after about 3 seconds.

## Remove

```bash
omarchy plugin remove blackcode.power-menu
```

The plugin keeps no files of its own outside its folder, so nothing else is left behind. If its entry stays in the bar layout in `~/.config/omarchy/shell.json`, the bar shows nothing in that spot; you can delete the `{"id": "blackcode.power-menu", ...}` entry by hand.

## Update

```bash
omarchy plugin update blackcode.power-menu
```

## Settings

These settings are keys on the widget's entry in `~/.config/omarchy/shell.json`.

`pinned` (default `true`) keeps the button at the far right edge of the bar,
even when other widgets are added later. It watches `shell.json` and runs
`omarchy bar move` to put the button back at the end of the right section. It
does nothing while the button is not on the bar. Set it to `false` to place the
button yourself:

```bash
omarchy bar set blackcode.power-menu pinned false --json
```

`confirm` (default `true`) controls which actions ask for confirmation. `true`
keeps the default (logout, reboot and shutdown), `false` skips confirmation
for every action, and a JSON array of action keys confirms only those actions
(an empty array disables confirmation as well); non-string entries are
ignored:

```bash
omarchy bar set blackcode.power-menu confirm false --json
omarchy bar set blackcode.power-menu confirm '["shutdown"]' --json
```

`armDelayMs` (default `300`, clamped to 0-5000) is how long the confirmation
dialog ignores Enter after opening, so the key press that opened it cannot
confirm. Raise it for a longer fresh-press requirement, or set it to `0` to
accept a fresh Enter immediately:

```bash
omarchy bar set blackcode.power-menu armDelayMs 500 --json
```

`probeTimeoutMs` (default `2000`, clamped to 300-10000) is how long each
availability helper (`omarchy-sleep-disabled`, `omarchy-toggle-enabled`,
`omarchy-hibernation-available`) may run before being timed out. Non-numeric,
`NaN` or infinite values fall back to `2000`:

```bash
omarchy bar set blackcode.power-menu probeTimeoutMs 1500 --json
```

`showUptime` (default `true`) shows the uptime line in the header and refreshes
it every 60 seconds while the panel is open. Non-boolean values fall back to
`true`. Set it to `false` to hide the line and stop the uptime timer:

```bash
omarchy bar set blackcode.power-menu showUptime false --json
```

`showShortcutHint` (default `true`) shows the separator and keyboard shortcut
hint at the bottom of the panel. Non-boolean values fall back to `true`:

```bash
omarchy bar set blackcode.power-menu showShortcutHint false --json
```

`disabledActions` (default `[]`) hides actions from the menu. Valid keys are
`lock`, `logout`, `suspend`, `hibernate`, `reboot` and `shutdown`; other
entries and non-string values are ignored. A hidden action keeps its fixed
number unused, so number keys never trigger it:

```bash
omarchy bar set blackcode.power-menu disabledActions '["hibernate", "shutdown"]' --json
```

To restore every action, set it back to an empty list:

```bash
omarchy bar set blackcode.power-menu disabledActions '[]' --json
```

`customActions` (default `[]`) adds up to 3 extra actions assigned fixed number
keys `7`–`9`. Each entry is an object with `key`, `label`, `command`, optional
`icon` (defaults to `󰆍`), and optional `confirm` (defaults to `false`). Keys
must match `[a-z0-9][a-z0-9_-]*` (max 32 chars), cannot duplicate another custom
key or reuse a built-in key (`lock`, `logout`, `suspend`, `hibernate`, `reboot`,
`shutdown`), `label` is capped at 64 chars, `icon` at 8 chars and `command` at
1024 chars. Invalid entries are dropped:

```bash
omarchy bar set blackcode.power-menu customActions '[{"key":"firmware","label":"BIOS / UEFI","icon":"󰍛","command":"systemctl reboot --firmware-setup","confirm":true}]' --json
```

Custom actions share the same safeguards as built-in actions: they work with
`disabledActions` and `confirm`, run detached with the `notify-send` failure
wrapper and argument quoting, and render `label` and `icon` as `Text.PlainText`
so markup-shaped text is never interpreted.

> **Security note:** custom `command` strings run as your user when you activate
> them. Only add commands you trust, and set `"confirm": true` on destructive
> actions.

> **Settings UI note:** as of Omarchy `4.6.3-1`, `PluginRegistry.qml` and
> `omarchy-plugin-validate` only recognize `schemaVersion: 1` metadata
> (`id`, `name`, `version`, `kinds`, `entryPoints`, and `barWidget` display
> fields) and do not expose a settings form schema for `bar-widget` plugins.
> Keep using `omarchy bar set blackcode.power-menu ...` to configure options.

## License

MIT
