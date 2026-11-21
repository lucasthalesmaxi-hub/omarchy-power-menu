"""Static and stubbed-shell tests for Panel.qml (no QML runtime is available).

Run: python3 -B tests/test_panel.py   (never locks, suspends or reboots: the lock
command is run against stub omarchy-system-lock / omarchy-shell scripts on PATH.)
"""
import os, re, stat, subprocess, sys, tempfile, unittest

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


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    unittest.main()
