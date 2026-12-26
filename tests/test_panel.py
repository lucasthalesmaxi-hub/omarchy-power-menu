"""Static and stubbed-shell tests for Panel.qml (no QML runtime is available).

Run: python3 -B tests/test_panel.py   (never locks, suspends or reboots: the lock
command is run against stub omarchy-system-lock / omarchy-shell scripts on PATH.)
"""
import json, os, re, stat, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QML = open(os.path.join(ROOT, "Panel.qml"), encoding="utf-8").read()


def lock_command():
    m = re.search(r'property string lockCommand: "(.*)"\n', QML)
    assert m, "lockCommand not found"
    return m.group(1).replace('\\"', '"')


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


class Confirmation(unittest.TestCase):
    def test_cancel_preselected(self):
        self.assertIn("confirm.selectedIndex = 0", QML)
        self.assertNotIn("confirm.selectedIndex = 1", QML)

    def test_ignores_autorepeat_and_requires_arming(self):
        self.assertIn("event.isAutoRepeat", QML)
        self.assertIn("!root.confirmArmed", QML)
        self.assertIn("armTimer.restart()", QML)


class Availability(unittest.TestCase):
    def test_hidden_until_probe_done(self):
        self.assertIn("property bool probeDone: false", QML)
        self.assertIn("probeDone && suspendAvailable", QML)
        self.assertIn("probeDone && hibernateAvailable", QML)
        self.assertIn("property bool suspendAvailable: false", QML)

    def test_probe_reset_on_each_open(self):
        self.assertRegex(QML, r"function refresh\(\) \{\s*probeDone = false")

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

    def test_notification_quotes_both_arguments(self):
        self.assertIn('Commons.Translations', QML)
        self.assertIn('Qt.resolvedUrl("i18n")', QML)
        # Each translated argument needs its own shellQuote call: quoting only
        # the title must not satisfy the test for the message.
        self.assertIn('Util.shellQuote(strings.t("notify.title"))', QML)
        self.assertIn(
            'Util.shellQuote(strings.t("notify.failed").arg(action.label))', QML)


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
