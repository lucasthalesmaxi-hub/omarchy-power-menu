"""Static, stubbed-shell and generated-command tests for Panel.qml.

Run: python3 -B tests/test_panel.py   (never locks, suspends or reboots: every
command runs against stub omarchy-* / systemctl / notify-send scripts on PATH.)
"""
import importlib.util, json, os, re, shlex, stat, subprocess, sys, tempfile, time, unittest
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QML = open(os.path.join(ROOT, "Panel.qml"), encoding="utf-8").read()


def write_stub(directory, name, body):
    path = os.path.join(directory, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write("#!/bin/bash\n" + body + "\n")
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)
    return path


def lock_command():
    m = re.search(r'property string lockCommand: "(.*)"\n', QML)
    assert m, "lockCommand not found"
    return m.group(1).replace('\\"', '"')


def function_expr(name):
    """Return the QML function's return expression (string concatenation only)."""
    m = re.search(r"function\s+" + re.escape(name) + r"\s*\([^)]*\)\s*\{\s*return\s+(.*?)\n  \}",
                  QML, re.S)
    assert m, name + " not found"
    return m.group(1)


def probe_command():
    m = re.search(r"id: probe\s*\n\s*command: (\[.*?\])\s*\n\s*onExited:", QML, re.S)
    assert m, "probe command not found"
    return eval(m.group(1), {"__builtins__": {}})


def run_lock(lock_exit, state_replies):
    """state_replies: what `omarchy-shell lock isLocked` prints, one per call (last repeats)."""
    with tempfile.TemporaryDirectory() as d:
        def script(name, body):
            p = os.path.join(d, name)
            with open(p, "w") as f:
                f.write("#!/bin/bash\n" + body)
            os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
        script("omarchy-system-lock", "exit %d\n" % lock_exit)
        cnt = os.path.join(d, "n")
        replies = " ".join(state_replies)
        script("omarchy-shell",
               'n=$(cat %s 2>/dev/null || echo 0); r=(%s); i=$n; (( i >= ${#r[@]} )) && i=$((${#r[@]}-1)); '
               'echo $((n+1)) > %s; echo "${r[$i]}"\n' % (cnt, replies, cnt))
        env = dict(os.environ, PATH=d + ":" + os.environ["PATH"])
        return subprocess.run(["bash", "-c", lock_command()], env=env, timeout=10).returncode


class LockCommand(unittest.TestCase):
    def test_locked(self):
        self.assertEqual(run_lock(0, ["false", "true"]), 0)

    def test_ipc_failed_zero_exit_is_failure(self):
        self.assertNotEqual(run_lock(0, ["false"]), 0)

    def test_unreachable_shell_is_failure(self):
        self.assertNotEqual(run_lock(0, [""]), 0)

    def test_lock_helper_failure(self):
        self.assertNotEqual(run_lock(1, ["true"]), 0)

    def test_lock_action_uses_verified_command(self):
        self.assertRegex(QML, r'key: "lock".*command: lockCommand')
        self.assertNotIn('command: "omarchy-system-lock"', QML)


def run_system_command(action, stubs, extra_env=None):
    expr = function_expr("systemCommand")
    command = eval("(" + expr + ")", {"__builtins__": {}}, {"action": action})
    with tempfile.TemporaryDirectory() as d:
        for name, body in stubs.items():
            write_stub(d, name, body)
        marker = os.path.join(d, "called")
        env = dict(os.environ, PATH=d + ":/usr/bin:/bin", MARKER=marker)
        env.update(extra_env or {})
        result = subprocess.run(["bash", "-c", command], env=env, timeout=10)
        if os.path.exists(marker):
            with open(marker, encoding="utf-8") as f:
                called = f.read()
        else:
            called = ""
        return result.returncode, called


class SystemCommandBehavior(unittest.TestCase):
    OLD = 'printf "%s" "old" > "$MARKER"; exit "${STUB_EXIT:-0}"'
    NEW = 'printf "new %s" "$*" > "$MARKER"; exit "${STUB_EXIT:-0}"'

    def test_uses_old_wrapper_when_present(self):
        self.assertEqual(run_system_command("logout", {"omarchy-system-logout": self.OLD,
                                                       "omarchy": self.NEW}), (0, "old"))

    def test_falls_back_to_omarchy_system_for_each_action(self):
        for action in ("logout", "reboot", "shutdown"):
            with self.subTest(action=action):
                code, called = run_system_command(action, {"omarchy": self.NEW})
                self.assertEqual((code, called), (0, f"new system {action}"))

    def test_failure_exit_code_is_preserved(self):
        code, called = run_system_command(
            "shutdown",
            {"omarchy-system-shutdown": self.OLD, "omarchy": self.NEW},
            {"STUB_EXIT": "7"})
        self.assertEqual((code, called), (7, "old"))


def run_probe(extra_env=None):
    with tempfile.TemporaryDirectory() as d:
        write_stub(d, "omarchy-sleep-disabled", 'exit "${STUB_SLEEP_DISABLED:-1}"')
        write_stub(d, "omarchy-toggle-enabled", 'exit "${STUB_SUSPEND_OFF:-1}"')
        write_stub(d, "omarchy-hibernation-available",
                   'if [ "${STUB_HANG:-0}" = 1 ]; then sleep 30; fi; exit "${STUB_HIBERNATE:-0}"')
        env = dict(os.environ, PATH=d + ":/usr/bin:/bin")
        env.update(extra_env or {})
        result = subprocess.run(probe_command(), env=env, capture_output=True,
                                text=True, timeout=10)
        lines = result.stdout.strip().splitlines()
        flags = lines[0].split(" ") if lines else []
        seconds = int(lines[1]) if len(lines) > 1 else -1
        return result.returncode, flags, seconds


class ProbeBehavior(unittest.TestCase):
    def test_all_available(self):
        code, flags, seconds = run_probe()
        self.assertEqual(code, 0)
        self.assertEqual(flags, ["1", "1"])
        self.assertGreaterEqual(seconds, 0)

    def test_sleep_disabled_hides_suspend_and_hibernate(self):
        code, flags, _ = run_probe({"STUB_SLEEP_DISABLED": "0"})
        self.assertEqual((code, flags), (0, ["0", "0"]))

    def test_suspend_toggle_hides_only_suspend(self):
        code, flags, _ = run_probe({"STUB_SUSPEND_OFF": "0"})
        self.assertEqual((code, flags), (0, ["0", "1"]))

    def test_hibernation_unavailable_hides_only_hibernate(self):
        code, flags, _ = run_probe({"STUB_HIBERNATE": "1"})
        self.assertEqual((code, flags), (0, ["1", "0"]))

    def test_hung_helper_times_out(self):
        started = time.monotonic()
        code, flags, _ = run_probe({"STUB_HANG": "1"})
        elapsed = time.monotonic() - started
        self.assertEqual((code, flags), (0, ["1", "0"]))
        self.assertLess(elapsed, 5)


class Template(str):
    def arg(self, value):
        return str.replace(self, "%1", str(value))


class Strings:
    def __init__(self, catalogs):
        self.catalogs = catalogs

    def t(self, key):
        return Template(self.catalogs["en"][key])


class FailureNoticeBehavior(unittest.TestCase):
    def command_for(self, command, label):
        expr = function_expr("withFailureNotice")
        with open(os.path.join(ROOT, "i18n", "en.json"), encoding="utf-8") as f:
            catalogs = {"en": json.load(f)}
        action = SimpleNamespace(command=command, label=label)
        context = {
            "action": action,
            "strings": Strings(catalogs),
            "Util": SimpleNamespace(shellQuote=shlex.quote),
        }
        return eval("(" + expr + ")", {"__builtins__": {}}, context)

    def test_failure_quotes_and_preserves_arguments(self):
        with tempfile.TemporaryDirectory() as d:
            marker = os.path.join(d, "notify")
            write_stub(d, "notify-send",
                       'for a in "$@"; do printf "%s\\0" "$a"; done > "$MARKER"')
            pwned = os.path.join(d, "pwned")
            label = "O'Reilly \"quoted\" $HOME; touch " + pwned
            env = dict(os.environ, PATH=d + ":/usr/bin:/bin", MARKER=marker)
            result = subprocess.run(["bash", "-c", self.command_for("false", label)],
                                    env=env, timeout=10)
            self.assertEqual(result.returncode, 0)
            with open(marker, encoding="utf-8") as f:
                args = f.read().split("\0")[:-1]
            self.assertEqual(args, ["-u", "critical", "Power menu", label + " failed"])
            self.assertFalse(os.path.exists(pwned))

    def test_success_does_not_notify(self):
        with tempfile.TemporaryDirectory() as d:
            marker = os.path.join(d, "notify")
            write_stub(d, "notify-send", 'printf "called" > "$MARKER"')
            env = dict(os.environ, PATH=d + ":/usr/bin:/bin", MARKER=marker)
            result = subprocess.run(["bash", "-c", self.command_for("true", "Logout")],
                                    env=env, timeout=10)
            self.assertEqual(result.returncode, 0)
            self.assertFalse(os.path.exists(marker))


class Confirmation(unittest.TestCase):
    def test_cancel_preselected(self):
        self.assertIn("confirm.selectedIndex = 0", QML)
        self.assertNotIn("confirm.selectedIndex = 1", QML)

    def test_ignores_autorepeat_and_requires_arming(self):
        self.assertIn("event.isAutoRepeat", QML)
        self.assertIn("!root.confirmArmed", QML)
        self.assertIn("armTimer.restart()", QML)


class ConfirmationConfig(unittest.TestCase):
    def test_confirm_accepts_true_false_or_action_list(self):
        self.assertIn('setting("confirm", true)', QML)
        self.assertIn("if (value === false) return []", QML)
        self.assertIn("if (Array.isArray(value)) {", QML)
        self.assertIn(
            "return allActions.filter(function(a) { return a.confirm }).map(function(a) { return a.key })",
            QML)
        self.assertIn("if (root.confirmActions.indexOf(action.key) >= 0) {", QML)
        self.assertNotIn("confirmDestructive", QML)

    def test_pending_confirmation_closes_when_action_no_longer_confirmed(self):
        self.assertIn("onConfirmActionsChanged", QML)
        self.assertIn(
            "if (pendingAction && confirmActions.indexOf(pendingAction.key) < 0) pendingAction = null",
            QML)

    def test_arm_delay_defaults_clamps_and_drives_timer(self):
        self.assertIn('setting("armDelayMs", 300)', QML)
        self.assertIn("Math.max(0, Math.min(5000, Math.round(value)))", QML)
        self.assertIn("interval: root.confirmArmDelay", QML)


class Availability(unittest.TestCase):
    def test_hidden_until_probe_done(self):
        self.assertIn("property bool probeDone: false", QML)
        self.assertIn("probeDone && suspendAvailable", QML)
        self.assertIn("probeDone && hibernateAvailable", QML)
        self.assertIn("property bool suspendAvailable: false", QML)

    def test_probe_uses_cached_answer_while_rechecking(self):
        start = QML.index("function refresh() {")
        body = QML[start:QML.index("\n  }", start)]
        self.assertNotIn("probeDone = false", body)
        self.assertIn("probe.running = true", body)
        # onOpenedChanged calls refresh() so each open still re-checks.
        opened = QML.index("onOpenedChanged:")
        self.assertIn("refresh()", QML[opened:opened + 120])

    def test_each_availability_helper_has_a_timeout(self):
        self.assertEqual(QML.count("timeout 2 omarchy-"), 3)
        for helper in ("omarchy-sleep-disabled", "omarchy-toggle-enabled",
                       "omarchy-hibernation-available"):
            self.assertIn("timeout 2 " + helper, QML)

    def test_trigger_rejects_hidden_actions(self):
        self.assertIn("root.actions.indexOf(action) < 0", QML)

    def test_sleep_disabled_hides_suspend_and_hibernate(self):
        self.assertIn('d=0; command -v omarchy-sleep-disabled', QML)
        self.assertIn('"s=1; [ \\"$d\\" = 1 ] && s=0;', QML)
        self.assertIn('"h=0; [ \\"$d\\" = 0 ] && command -v omarchy-hibernation-available', QML)


class KeyboardNumbers(unittest.TestCase):
    def test_numbers_are_fixed_to_actions(self):
        for key, number in (("lock", 1), ("logout", 2), ("suspend", 3),
                            ("hibernate", 4), ("reboot", 5), ("shutdown", 6)):
            self.assertRegex(QML, rf'key: "{key}",\s+number: {number},')
        self.assertIn("text: String(row.modelData.number)", QML)
        self.assertNotIn("String(row.index + 1)", QML)

    def test_number_keys_only_accept_single_digit(self):
        self.assertIn("if (!/^[1-9]$/.test(t)) return", QML)
        self.assertIn("root.actionByNumber(parseInt(t, 10))", QML)


class DisabledActions(unittest.TestCase):
    def test_setting_defaults_to_empty_list_and_is_normalized(self):
        self.assertIn('setting("disabledActions", [])', QML)
        self.assertIn("Array.isArray(value)", QML)
        self.assertIn('typeof key === "string"', QML)
        self.assertIn("key.trim().toLowerCase()", QML)

    def test_disabled_filter_runs_before_availability_checks(self):
        filter_start = QML.index("readonly property var actions:")
        disabled_pos = QML.index("disabledActions.indexOf(a.key) >= 0", filter_start)
        suspend_pos = QML.index('if (a.key === "suspend")', filter_start)
        hibernate_pos = QML.index('if (a.key === "hibernate")', filter_start)
        self.assertLess(disabled_pos, suspend_pos)
        self.assertLess(disabled_pos, hibernate_pos)

    def test_hidden_action_cannot_be_selected_or_confirmed(self):
        self.assertIn("if (!action || root.actions.indexOf(action) < 0) return", QML)
        self.assertIn("function actionByNumber(n)", QML)
        start = QML.index("function actionByNumber(n)")
        end = QML.index("function moveCursor(dy)", start)
        self.assertIn("root.actions[i]", QML[start:end])
        self.assertIn(
            "if (pendingAction && actions.indexOf(pendingAction) < 0) pendingAction = null", QML)

    def test_readme_documents_the_setting(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            readme = f.read()
        self.assertIn("disabledActions", readme)
        self.assertIn(
            """omarchy bar set blackcode.power-menu disabledActions '["hibernate", "shutdown"]' --json""",
            readme)
        self.assertIn("""omarchy bar set blackcode.power-menu confirm '["shutdown"]' --json""", readme)
        self.assertIn("omarchy bar set blackcode.power-menu armDelayMs 500 --json", readme)


class HintsAndAccessibility(unittest.TestCase):
    def test_shortcut_hint_is_rendered_and_centered(self):
        self.assertIn('text: strings.t("panel.shortcuts")', QML)
        self.assertIn("horizontalAlignment: Text.AlignHCenter", QML)
        self.assertIn("wrapMode: Text.WordWrap", QML)

    def test_bar_button_has_accessible_name_and_description(self):
        self.assertIn("Accessible.role: Accessible.Button", QML)
        self.assertIn('Accessible.name: strings.t("panel.title")', QML)
        self.assertIn('Accessible.description: strings.t("panel.accessible")', QML)

    def test_action_rows_have_accessible_name_and_shortcut(self):
        self.assertIn("Accessible.name: row.modelData.label", QML)
        self.assertIn('Accessible.description: strings.t("action.shortcut").arg(row.modelData.number)', QML)
        catalogs = {}
        for code in ("en", "pt-BR"):
            with open(os.path.join(ROOT, "i18n", code + ".json"), encoding="utf-8") as f:
                catalogs[code] = json.load(f)
        self.assertIn("%1", catalogs["en"]["action.shortcut"])
        self.assertIn("%1", catalogs["pt-BR"]["action.shortcut"])


class Manifest(unittest.TestCase):
    def test_manifest_matches_qml_and_entry_files(self):
        with open(os.path.join(ROOT, "manifest.json"), encoding="utf-8") as f:
            manifest = json.load(f)
        self.assertEqual(manifest["schemaVersion"], 1)
        self.assertEqual(manifest["id"], "blackcode.power-menu")
        self.assertEqual(manifest["entryPoints"]["barWidget"], "Panel.qml")
        self.assertTrue(os.path.isfile(os.path.join(ROOT, manifest["entryPoints"]["barWidget"])))
        self.assertIn("bar-widget", manifest["kinds"])
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "LICENSE")))
        self.assertIn('moduleName: "blackcode.power-menu"', QML)
        self.assertRegex(manifest["version"], r"^\d+\.\d+\.\d+$")


class Release(unittest.TestCase):
    def test_manifest_version_is_documented(self):
        with open(os.path.join(ROOT, "manifest.json"), encoding="utf-8") as f:
            manifest = json.load(f)
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            readme = f.read()
        self.assertIn("## What's new in " + manifest["version"], readme)



class Translations(unittest.TestCase):
    def load_catalog(self, code):
        path = os.path.join(ROOT, "i18n", f"{code}.json")
        self.assertTrue(os.path.isfile(path), f"missing {path}")
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def test_pt_br_matches_english_keys(self):
        en = self.load_catalog("en")
        pt_br = self.load_catalog("pt-BR")
        self.assertEqual(set(pt_br.keys()), set(en.keys()))
        for key, english_value in en.items():
            value = pt_br[key]
            # A plural entry flattened to a string would still be accepted by
            # a loose check, but `strings.tn` would no longer find its forms.
            self.assertIs(type(value), type(english_value), key)
            if isinstance(english_value, dict):
                self.assertEqual(set(value), set(english_value), key)
                for form, text in value.items():
                    self.assertIsInstance(text, str, f"{key}.{form}")
                    self.assertTrue(text, f"{key}.{form}")
            else:
                self.assertIsInstance(value, str, key)
                self.assertTrue(value, key)

    def test_panel_uses_each_translation_for_its_field(self):
        # A key appearing somewhere in Panel.qml is not enough: the title must
        # bind the title key, each action its own label, and so on.
        self.assertIn('tooltipText: strings.t("panel.title")', QML)
        self.assertIn('text: strings.t("panel.title")', QML)
        self.assertIn('strings.t("panel.uptime").arg(root.uptimeText)', QML)
        self.assertIn('strings.t("uptime.zeroMinutes")', QML)
        for unit in ("day", "hour", "minute"):
            self.assertIn(f'strings.tn("uptime.{unit}", {unit}s)', QML)
        for action in ("lock", "logout", "suspend", "hibernate", "reboot", "shutdown"):
            self.assertRegex(
                QML, rf'key: "{action}".*?label: strings\.t\("action\.{action}"\)')
        self.assertIn('strings.t("confirm.message").arg(root.pendingAction.label)', QML)
        self.assertIn('strings.t("confirm.fallback")', QML)
        self.assertIn('strings.t("panel.shortcuts")', QML)
        self.assertIn('strings.t("panel.accessible")', QML)
        self.assertIn('strings.t("action.shortcut").arg(row.modelData.number)', QML)

    def test_notification_quotes_both_arguments(self):
        self.assertIn('Commons.Translations', QML)
        self.assertIn('Qt.resolvedUrl("i18n")', QML)
        # Each translated argument needs its own shellQuote call: quoting only
        # the title must not satisfy the test for the message.
        self.assertIn('Util.shellQuote(strings.t("notify.title"))', QML)
        self.assertIn(
            'Util.shellQuote(strings.t("notify.failed").arg(action.label))', QML)


def release_notes_module():
    path = os.path.join(ROOT, "scripts", "release_notes.py")
    assert os.path.isfile(path), "scripts/release_notes.py missing"
    spec = importlib.util.spec_from_file_location("release_notes", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ReleaseAutomation(unittest.TestCase):
    def test_tag_workflow_runs_every_gate_before_publishing(self):
        path = os.path.join(ROOT, ".github", "workflows", "release.yml")
        self.assertTrue(os.path.isfile(path))
        with open(path, encoding="utf-8") as f:
            workflow = f.read()
        self.assertIn("tags:", workflow)
        self.assertIn('"v*"', workflow)
        self.assertIn("contents: write", workflow)
        self.assertIn("python3 -B tests/test_panel.py", workflow)
        self.assertIn("qmllint Panel.qml", workflow)
        self.assertIn("omarchy plugin validate .", workflow)
        self.assertIn("scripts/release_notes.py", workflow)
        self.assertIn("--notes-file", workflow)
        self.assertIn("gh release create", workflow)
        self.assertLess(workflow.index("scripts/release_notes.py"),
                        workflow.index("gh release create"))
        self.assertLess(workflow.index("Run plugin tests"),
                        workflow.index("Publish GitHub Release"))

    def test_validator_is_pinned_and_checksummed(self):
        for name in ("tests.yml", "release.yml"):
            with open(os.path.join(ROOT, ".github", "workflows", name),
                      encoding="utf-8") as f:
                workflow = f.read()
            self.assertIn("OMARCHY_VALIDATOR_REF: v4.6.3", workflow, name)
            self.assertIn("OMARCHY_VALIDATOR_SHA256: " + "b6f6aba33a329a5ccd339050fbb2ce82272b791dd1f0d6a28c1837caa035b8c4",
                          workflow, name)
            self.assertIn("sha256sum -c -", workflow, name)

    def test_actions_use_node24_releases(self):
        # Actions on Node 20 emit deprecation annotations on GitHub runners.
        for name in ("tests.yml", "release.yml"):
            with open(os.path.join(ROOT, ".github", "workflows", name),
                      encoding="utf-8") as f:
                workflow = f.read()
            self.assertIn("actions/checkout@v7", workflow, name)
            self.assertIn("actions/setup-python@v7", workflow, name)
            self.assertNotIn("actions/checkout@v4", workflow, name)
            self.assertNotIn("actions/setup-python@v5", workflow, name)

    def test_readme_notes_are_extracted_up_to_next_section(self):
        notes = release_notes_module()
        readme = ("# Title\n\n## What's new in 1.3.0\n\nFirst line.\nSecond line.\n\n"
                  "## What's new in 1.2.7\n\nOld notes.\n")
        self.assertEqual(notes.readme_section(readme, "1.3.0"),
                         "First line.\nSecond line.")
        body = notes.release_notes(readme, "1.3.0")
        self.assertIn("First line.\nSecond line.", body)
        self.assertIn("Install: `omarchy plugin add", body)
        self.assertNotIn("Old notes.", body)
        with self.assertRaises(notes.ReleaseError):
            notes.readme_section(readme, "9.9.9")
        with self.assertRaises(notes.ReleaseError):
            notes.readme_section("## What's new in 1.3.0\n\n## Next\n", "1.3.0")

    def test_tag_must_match_manifest_version(self):
        notes = release_notes_module()
        with tempfile.TemporaryDirectory() as d:
            manifest = os.path.join(d, "manifest.json")
            readme = os.path.join(d, "README.md")
            notes_out = os.path.join(d, "notes.md")
            with open(manifest, "w", encoding="utf-8") as f:
                json.dump({"version": "1.3.0"}, f)
            with open(readme, "w", encoding="utf-8") as f:
                f.write("## What's new in 1.3.0\n\nNotes.\n")
            code = notes.main(["--tag", "v1.3.0", "--manifest", manifest,
                               "--readme", readme, "--notes-out", notes_out])
            self.assertEqual(code, 0)
            with open(notes_out, encoding="utf-8") as f:
                self.assertIn("Notes.", f.read())
            for tag in ("v1.3.1", "1.3.0", "v1.3"):
                self.assertNotEqual(notes.main(["--tag", tag, "--manifest", manifest,
                                                "--readme", readme]), 0, tag)

    def test_current_manifest_version_passes_release_checks(self):
        notes = release_notes_module()
        with open(os.path.join(ROOT, "manifest.json"), encoding="utf-8") as f:
            manifest = json.load(f)
        self.assertEqual(notes.main([
            "--tag", "v" + manifest["version"],
            "--manifest", os.path.join(ROOT, "manifest.json"),
            "--readme", os.path.join(ROOT, "README.md"),
            "--notes-out", os.devnull,
        ]), 0)


class ContributionWorkflow(unittest.TestCase):
    def test_templates_exist_and_match_validation_checklist(self):
        for rel in (".github/ISSUE_TEMPLATE/bug_report.yml",
                    ".github/ISSUE_TEMPLATE/feature_request.yml",
                    ".github/ISSUE_TEMPLATE/config.yml",
                    ".github/PULL_REQUEST_TEMPLATE.md",
                    "CONTRIBUTING.md"):
            self.assertTrue(os.path.isfile(os.path.join(ROOT, rel)), rel)
        with open(os.path.join(ROOT, ".github", "ISSUE_TEMPLATE", "bug_report.yml"),
                  encoding="utf-8") as f:
            self.assertIn('labels: ["bug"]', f.read())
        with open(os.path.join(ROOT, ".github", "ISSUE_TEMPLATE",
                               "feature_request.yml"), encoding="utf-8") as f:
            self.assertIn('labels: ["enhancement"]', f.read())
        with open(os.path.join(ROOT, ".github", "PULL_REQUEST_TEMPLATE.md"),
                  encoding="utf-8") as f:
            pr = f.read()
        for command in ("python3 -B tests/test_panel.py", "qmllint Panel.qml",
                        "omarchy plugin validate .", "manifest.json",
                        "i18n/en.json", "i18n/pt-BR.json"):
            self.assertIn(command, pr)
        with open(os.path.join(ROOT, "CONTRIBUTING.md"), encoding="utf-8") as f:
            contributing = f.read()
        for label in ("bug", "enhancement", "safety", "i18n", "docs", "release"):
            self.assertIn("`" + label + "`", contributing)
        self.assertIn("git merge-base", open(
            os.path.join(ROOT, ".github", "workflows", "release.yml"),
            encoding="utf-8").read())

    def test_readme_documents_roadmap_and_compatibility_matrix(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            readme = f.read()
        self.assertIn("ROADMAP.md", readme)
        self.assertIn("CONTRIBUTING.md", readme)
        for version in ("4.5.x", "4.6.x", "4.7.x"):
            self.assertIn("| " + version + " |", readme)
        self.assertIn("passive, read-only reference", readme)
        self.assertIn("cdelcollado/omarchy-power-menu", readme)
        self.assertIn("never auto-merged", readme)


class MouseRows(unittest.TestCase):
    # A JS array used as a Repeater model hands each delegate its own copy of
    # the item, so identity against root.actions fails and trigger()'s guard
    # rejected every click. Rows must select by position instead.
    def test_row_click_selects_by_index(self):
        self.assertIn("onClicked: root.trigger(root.actions[row.index])", QML)
        self.assertNotIn("root.trigger(row.modelData)", QML)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    unittest.main()
