# Power Menu — Roadmap & Agent Playbook

> **Project:** Omarchy Power Menu (`blackcode.power-menu`)
> **Maintained fork:** [lucasthalesmaxi-hub/omarchy-power-menu](https://github.com/lucasthalesmaxi-hub/omarchy-power-menu)
> **Baseline:** v1.3.0 (2026-12-26)
> **Audience:** maintainers, contributors and AI agents. Read this file before picking up work.

This document is the single source of truth for the improvement pipeline. It explains what is
planned, how work is validated, and how agents can claim and deliver tasks without stepping on
each other.

---

## 1. Current state (baseline v1.3.0)

| Area | Status |
|---|---|
| Plugin ID | `blackcode.power-menu` (do **not** rename: existing installs/config depend on it) |
| Actions | Fixed numbers: 1 Lock, 2 Logout, 3 Suspend, 4 Hibernate, 5 Reboot, 6 Shutdown |
| Settings | `pinned`, `confirm`, `armDelayMs`, `disabledActions` |
| Features | Availability probe with timeout/cache, per-action confirmation, safe Enter guard, failure notifications, keyboard navigation, shortcut hint, accessibility labels |
| i18n | `en`, `pt-BR` |
| Docs | `README.md`, `ROADMAP.md`, `CONTRIBUTING.md`, issue/PR templates |
| Tests | `python3 -B tests/test_panel.py` — 48 tests, static + generated-command/stub behavior + release metadata |
| CI | GitHub Actions: manifest/JSON validation, `qmllint Panel.qml`, `omarchy plugin validate`, test suite, release metadata check |
| Releases | `v1.2.4` … `v1.3.0` (Latest: `v1.3.0`), published automatically by the Release workflow from tags |
| Compatibility | Omarchy 4.5 and 4.6 supported; 4.7 pending verification (upstream `4.7.0` milestone still open) |
| Upstream | `cdelcollado/omarchy-power-menu` is dormant (last push 2026-11-05); this fork is 21 commits ahead and keeps upstream as a read-only reference |
| Open issues/PRs | None at baseline |

---

## 2. How to participate (humans and agents)

### Claiming work

1. Pick a task from the milestone checklists below (task IDs are `PM-###`).
2. If a GitHub issue does not exist yet, create one titled `[PM-###] <short description>` with the
   scope and acceptance criteria from this file.
3. Change the task status to `In progress` (update this file or the issue) before starting.
4. Only one implementation task touching `Panel.qml` should be in progress at a time to avoid
   conflicts; docs/i18n/test-only tasks may run in parallel when they do not overlap.
5. If you park a task, add a short note explaining why and set it back to `Ready`/`Backlog`.

### Branch and commit conventions

- Branch from up-to-date `main`:
  - `feat/pm-###-short-slug`
  - `fix/pm-###-short-slug`
  - `docs/pm-###-short-slug`
- Prefer a small, focused PR. Maintainers may merge urgent fixes directly to `main`.
- Use Conventional Commits, e.g. `feat: add custom actions`, `fix: fall back when lock query fails`,
  `docs: add roadmap and agent playbook`.
- Keep one logical change per commit/PR.

### Definition of Done (every task)

- [ ] Scope and acceptance criteria from this file satisfied.
- [ ] Tests added/updated for behavior changes (use stubs; never run real lock/suspend/reboot/shutdown).
- [ ] `python3 -B tests/test_panel.py` passes.
- [ ] `qmllint Panel.qml` passes (CI uses Qt 5; Qt 6 `qmllint` should be clean of new issues).
- [ ] `omarchy plugin validate .` passes.
- [ ] `i18n/en.json` and `i18n/pt-BR.json` updated for any new/changed user-facing text.
- [ ] `README.md` updated for user-facing settings/behavior.
- [ ] If `manifest.json` version is bumped, `README.md` has a matching `## What's new in <version>`
  section (an existing test enforces this).
- [ ] CI green; roadmap checklist/status updated in the same PR when applicable.

### Coordination rules

- Do **not** bump `manifest.json` version in every feature PR; bump at release/integration time to
  avoid version conflicts between branches.
- Keep the plugin ID, fixed action numbers 1–6, and existing setting names backwards compatible.
- Never execute real `lock`, `logout`, `suspend`, `hibernate`, `reboot` or `shutdown` commands in
  tests or automated runs; use temporary `PATH` stubs.
- Do not commit personal machine config, runtime state, build output or `~/.config/omarchy/shell.json`.
- Do not restart Hyprland from a task. Live smoke tests that need a shell restart require explicit
  user confirmation (a shell restart can trigger the lock screen).
- New settings must be documented in `README.md` with an `omarchy bar set blackcode.power-menu ...`
  example and covered by static/behavioral tests.
- Existing translations must be kept in sync; missing strings fall back to English, but new keys
  should be added to both `en.json` and `pt-BR.json` at minimum.

### Validation commands

```bash
cd ~/.config/omarchy/plugins/blackcode.power-menu
python3 -B tests/test_panel.py
qmllint Panel.qml
omarchy plugin validate .
python3 -m json.tool i18n/en.json >/dev/null
python3 -m json.tool i18n/pt-BR.json >/dev/null
python3 scripts/release_notes.py --version "$(jq -r .version manifest.json)" >/dev/null
```

Live smoke test (only when appropriate and with real actions avoided): open/close the panel,
navigate by keyboard, check the shortcut hint and confirm dialog behavior.

---

## 3. Pipeline overview

| Milestone | Theme | Status | Goal |
|---|---|---|---|
| [v1.3.0](#milestone-v130--foundation) | Foundation | Done | Repeatable releases, maintenance docs, contribution workflow |
| [v1.3.1](#milestone-v131--operational-robustness) | Operational robustness | Done | Harden lock fallback, probe timeout, uptime refresh, settings validation |
| [v1.4.0](#milestone-v140--safe-personalization) | Safe personalization | Done | Custom actions, dynamic shortcut hint, settings schema discovery |
| [v1.5.0](#milestone-v150--polish-i18n-accessibility) | Polish, i18n, accessibility | Done | UI toggles, extra locales, accessibility/RTL audit, visual checklist |
| [v2.0.0](#milestone-v200--extensibility-evaluate-demand) | Extensibility | Icebox | Evaluate extension API, headless render tests, packaging (only with demand) |

Recommended execution order: **v1.3.0 → v1.3.1 → v1.4.0 → v1.5.0 → evaluate v2.0.0**.

---

## 4. Milestones & tasks

### Milestone v1.3.0 — Foundation

**Goal:** make the maintained fork self-sufficient and releases repeatable.

- [x] **PM-101 — Automate tag-driven releases**
  - `.github/workflows/release.yml` runs on `v*` tags: tag on `main`, tag × `manifest.json` ×
    README `## What's new in <version>` check, JSON validation, `qmllint`, `omarchy plugin
    validate` (official validator pinned from Omarchy `v4.6.3` by ref and SHA-256 when the CLI is
    absent), test suite, then `gh release create` with notes extracted by
    `scripts/release_notes.py`.
  - Acceptance: pushing a new `vX.Y.Z` tag produces a release with no manual steps after CI passes.

- [x] **PM-102 — Maintenance docs and compatibility matrix**
  - `README.md` has a 4.5/4.6/4.7 compatibility matrix, links `ROADMAP.md` and `CONTRIBUTING.md`,
    and documents the maintained-fork policy and dormant upstream (`cdelcollado/omarchy-power-menu`).
  - Acceptance: README links here; compatibility and upstream policy are explicit.

- [x] **PM-103 — Contribution workflow**
  - Added issue templates (`bug_report.yml`, `feature_request.yml`, `config.yml`), PR template
    with the validation checklist, and `CONTRIBUTING.md`; labels `safety`, `i18n`, `docs` and
    `release` created alongside existing `bug` and `enhancement`.
  - Acceptance: templates match the validation commands and Definition of Done in this file.

- [x] **PM-104 — Fork identity cleanup**
  - Plugin ID `blackcode.power-menu`, fixed action numbers 1–6 and existing setting names kept
    unchanged; `upstream` is fetch-only (`git remote set-url --push upstream DISABLED`) and
    documented as a passive reference whose changes are reviewed manually, never auto-merged.
  - Acceptance: no breaking changes to existing installs; policy documented.

### Milestone v1.3.1 — Operational robustness

**Goal:** remove fragile edge cases in lock verification, availability probing, uptime and settings.

- [x] **PM-201 — Lock verification fallback**
  - If `omarchy-shell lock isLocked` is unavailable or fails to answer, fall back to trusting the
    `omarchy-system-lock` exit status instead of always reporting failure.
  - Keep the real-lock-state check when available and the ~3 second bounded wait.
  - Add stub tests for: query present + locked, query present + never locks, query unavailable.
  - Acceptance: lock succeeds on systems without the query command; failure still notifies when the
    lock command itself fails.

- [x] **PM-202 — Configurable probe timeout (`probeTimeoutMs`)**
  - Add setting `probeTimeoutMs` (default `2000`, clamped to a safe range, e.g. 300–10000 ms).
  - Apply it to the three availability helpers (`omarchy-sleep-disabled`,
    `omarchy-toggle-enabled`, `omarchy-hibernation-available`).
  - Validate non-numeric/NaN values fall back to the default.
  - Acceptance: tests prove a hung helper times out within the configured bound and invalid values
    are handled safely; README documents the setting.

- [x] **PM-203 — Live uptime refresh while open**
  - Refresh the uptime label periodically (e.g. every 60 s) while the panel is open; stop the timer
    when closed.
  - Keep the existing probe cache and display behavior unchanged.
  - Acceptance: timer lifecycle covered by static tests; no background timer runs while closed.

- [x] **PM-204 — Settings normalization and edge-case tests**
  - Audit `confirm`, `disabledActions`, `armDelayMs` parsing for wrong JSON types, mixed case,
    whitespace and empty arrays.
  - Ensure invalid entries are ignored consistently and pending confirmation handling remains safe.
  - Acceptance: test matrix for each setting type and malformed input.

- [x] **PM-205 — Probe concurrency and stale-result regression tests**
  - Cover rapid open/close/reopen while a probe is in flight, overlapping settings changes, and a
    failed re-probe after a previous cached success.
  - Acceptance: stale output cannot overwrite a newer result; failed probe still hides
    Suspend/Hibernate.

### Milestone v1.4.0 — Safe personalization

**Goal:** let users adapt the menu without losing predictability or safety.

- [x] **PM-301 — Design and implement `customActions`**
  - Add `customActions` in the widget entry in `shell.json`: array of up to 3 objects
    `{ "key", "label", "icon", "command", "confirm" }`, using number keys 7–9.
  - Reject reserved/duplicate keys and invalid entries; normalize types.
  - Keep built-in actions 1–6 untouched and in fixed order.
  - Acceptance: schema/behavior documented and tested; invalid config cannot inject duplicate rows.

- [x] **PM-302 — Integrate custom actions with existing safety features**
  - Make `disabledActions` and `confirm` work with custom action keys.
  - Use the same failure-notice wrapper and quoting (`notify-send` on failure).
  - Ensure row labels/icons are rendered as plain text (no markup injection).
  - Acceptance: stub tests cover success, failure notification quoting, confirmation, disabling and
    keyboard/mouse activation for custom actions; README includes security notes.

- [x] **PM-303 — Dynamic shortcut hint for custom actions**
  - Update the keyboard hint/footer to reflect the visible action range (e.g. `1-8 actions`) and
    handle hidden/custom actions gracefully.
  - Acceptance: tests for default 1–6, hidden actions, and custom actions 7–9; no broken wrap in
    narrow panel widths.

- [x] **PM-304 — Settings schema / plugin-manager UI discovery**
  - Investigated `/usr/share/omarchy/shell/services/PluginRegistry.qml` and
    `/usr/share/omarchy/bin/omarchy-plugin-validate` on Omarchy `4.6.3-1`: `schemaVersion: 1`
    supports no settings form schema for `bar-widget` plugins.
  - Decision: keep `omarchy bar set` as the supported config interface and document this in
    `README.md`; keep `manifest.json` free of unsupported schema keys.

- [x] **PM-305 — Custom action docs and tests**
  - Add README examples for `customActions`, including confirmation and failure handling.
  - Cover all new keys in `i18n/en.json` and `i18n/pt-BR.json` where applicable.
  - Acceptance: README examples tested by existing docs tests; JSON catalogs valid.

### Milestone v1.5.0 — Polish, i18n, accessibility

**Goal:** improve daily UX, localization and accessibility.

- [x] **PM-401 — UI settings**
  - Add `showUptime` (default `true`) and `showShortcutHint` (default `true`).
  - Normalize non-boolean values and document both settings in README.
  - Acceptance: when hidden, elements do not occupy space; tests cover defaults and toggles.

- [x] **PM-402 — Responsive hint polish**
  - Review the shortcut hint wrapping at default panel width and with custom actions; adjust layout
    or wording if needed for narrow widths.
  - Acceptance: hint remains centered/readable in en and pt-BR at default size.

- [x] **PM-403 — Additional locales**
  - Add at least `es` and `de` catalogs alongside `en`/`pt-BR`.
  - Keep plural keys and placeholders valid; verify fallback behavior for missing keys.
  - Acceptance: JSON validation and translation tests pass for every shipped locale.

- [x] **PM-404 — Accessibility and RTL audit**
  - Review accessible roles/names/descriptions on the bar button, action rows, shortcut numbers and
    confirmation dialog focus.
  - Check contrast and layout under right-to-left locales/mirroring.
  - Acceptance: findings documented; any fixes covered by static tests and manual smoke checks.

- [x] **PM-405 — Visual smoke checklist and preview updates**
  - Document manual smoke steps and update preview screenshots if UI changes.
  - Acceptance: checklist references the current menu layout and is linked from README/ROADMAP.

### Milestone v2.0.0 — Extensibility (evaluate demand)

**Goal:** consider platform-level evolution only if real demand exists; never break existing installs.

- [ ] **PM-501 — Evaluate lightweight action/hook extension API**
  - Research whether other Omarchy plugins need to contribute actions or hooks; define a safe,
    minimal boundary if justified.
  - Acceptance: design note with go/no-go decision; no speculative public API without demand.

- [ ] **PM-502 — Headless panel render/smoke test automation**
  - Explore offscreen Quickshell/QML rendering checks for layout and footer hints.
  - Acceptance: repeatable automated check that does not require a live Hyprland session.

- [ ] **PM-503 — Community packaging and config migration**
  - Evaluate registry/awesome-list listing and whether any settings need versioned migration.
  - Acceptance: packaging checklist documented; migrations only if a breaking change exists.

---

## 5. Backlog, icebox and non-goals

### Candidate ideas not yet scheduled

| Idea | Value | Risk/Effort | Decision |
|---|---|---|---|
| Hold-to-confirm alternative | Medium | Medium | Icebox until requested; current fresh-press guard is safe |
| Configurable action order | Medium | Medium | Hold: fixed numbers 1–6 are muscle memory; revisit after custom actions |
| Session/battery-aware rows | Low | High | Likely duplicates Omarchy's built-in power panel |
| More custom actions beyond 3 | Low | Low | Only if `customActions` proves useful (number keys limited to 9) |
| Additional themes/icon styles | Low | Low | Accept community PRs if non-breaking |

### Explicit non-goals

- Do not rename plugin ID `blackcode.power-menu` or break existing setting names.
- Do not renumber built-in actions 1–6.
- Do not execute arbitrary untrusted commands automatically; custom commands are opt-in user config.
- Do not add network calls/telemetry to the plugin.
- Do not trigger shell/Hyprland restarts from the plugin itself.
- Do not weaken confirmation defaults without an explicit opt-out setting.

---

## 6. Release checklist

1. Ensure all target milestone tasks are checked and CI on `main` is green.
2. Bump `manifest.json` version (SemVer).
3. Add `## What's new in <version>` to `README.md` (required by tests).
4. Update `ROADMAP.md` statuses/milestones.
5. Run the full validation commands locally.
6. Commit with Conventional Commit, push `main`.
7. Create and push annotated tag `vX.Y.Z`; the **Release** workflow runs every gate and publishes
   the GitHub Release automatically with notes from the README (no manual publish step).
8. Sync any local clone/install (`~/.config/omarchy/plugins/blackcode.power-menu`,
   `~/Work/omarchy-power-menu`) if used locally.

---

## 7. Decision log

| Date | Decision |
|---|---|
| 2026-12-26 | Baseline v1.2.7 shipped with 40 tests and releases v1.2.4–v1.2.7. |
| 2026-12-26 | Keep plugin ID `blackcode.power-menu`; maintained fork is canonical; upstream kept read-only as reference. |
| 2026-12-26 | Pipeline starts with release automation/foundation (v1.3.0), then operational robustness (v1.3.1), before custom actions (v1.4.0). |
| 2026-12-26 | v1.3.0 shipped: tag-driven Release workflow (with official Omarchy validator pinned to v4.6.3 + SHA-256), README compatibility matrix (4.5/4.6 supported, 4.7 pending), `CONTRIBUTING.md`, issue/PR templates, labels `safety`/`i18n`/`docs`/`release`; `upstream` remote is fetch-only. |
| 2026-12-26 | v1.3.1 shipped: lock verification fallback (PM-201), configurable `probeTimeoutMs` (PM-202), live uptime refresh while open (PM-203), shared `normalizeActionKeys` + edge-case matrix (PM-204), monotonic probe run guard + concurrency/stale-result regression tests (PM-205). |
| 2026-12-26 | v1.4.0 shipped: `customActions` up to 3 entries on keys 7–9 with validation & safety integration (PM-301/302), dynamic shortcut hint range (PM-303), Omarchy 4.6.3 manifest schema discovery keeping `omarchy bar set` (PM-304), docs & regression tests including markup-shaped input (PM-305). |
| 2026-12-26 | v1.5.0 shipped: `showUptime` & `showShortcutHint` toggles with strict boolean normalization (PM-401), wrapped hint line-height polish (PM-402), `es` & `de` locale catalogs with full CI validation (PM-403), accessibility/RTL/contrast polish (`Accessible.ignored`, label elision, `Qt.alpha`) (PM-404), visual smoke checklist in `CONTRIBUTING.md` (PM-405). |
