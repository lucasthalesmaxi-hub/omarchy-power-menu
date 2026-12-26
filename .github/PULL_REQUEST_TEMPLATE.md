## Summary

<!-- What changes for users or maintainers? Link the `PM-###` task or issue. -->

- Task / issue: PM-

## Validation checklist

- [ ] Scope and acceptance criteria from `ROADMAP.md` (or the linked issue) are satisfied.
- [ ] Tests added or updated for behavior changes, using stubs only (never real lock/logout/suspend/hibernate/reboot/shutdown).
- [ ] `python3 -B tests/test_panel.py` passes.
- [ ] `qmllint Panel.qml` passes.
- [ ] `omarchy plugin validate .` passes.
- [ ] `python3 -m json.tool manifest.json >/dev/null` and both translation catalogs validate.
- [ ] `i18n/en.json` and `i18n/pt-BR.json` updated for any new or changed user-facing text.
- [ ] `README.md` updated for user-facing settings or behavior.
- [ ] If `manifest.json` version changed, `README.md` has a matching `## What's new in <version>` section.
- [ ] Plugin ID `blackcode.power-menu`, fixed action numbers 1–6 and existing setting names are unchanged.
- [ ] No personal config, credentials, runtime state, build output or `~/.config/omarchy/shell.json` committed.
- [ ] Compatibility checked against the supported Omarchy versions in the README matrix (note any versions tested not yet listed there).
- [ ] `ROADMAP.md` task/status updated when applicable.

## Validation output

<!-- Paste the commands you ran and a short result summary, or link the green CI run. -->

## Labels

<!-- Apply the relevant labels: bug, enhancement, safety, i18n, docs, release. -->
