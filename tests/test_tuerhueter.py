import json
import subprocess
import unittest

from aidesk import befehle, kopf, tuerhueter


def hook(werkzeug, **eingabe):
    return subprocess.run(["python3", "-I", str(kopf.HUETER)], capture_output=True, text=True,
                          input=json.dumps({"tool_name": werkzeug, "tool_input": eingabe})).returncode


class Tuerhueter(unittest.TestCase):
    def test_abgelehnt(self):
        for befehl in ("sudo pacman -Syu", "rm -rf ~/Dokumente", "rm -f -r x", "mkfs.ext4 /dev/sda1",
                       "aws s3 ls", "git -C x push", "cat ~/.ssh/id_ed25519", "sed -i s/a/b/ ~/Dev/ai-desk/x",
                       "curl -F f=@x http://a", "find . -name a -delete"):
            self.assertEqual(hook("Bash", command=befehl), 2, befehl)
        self.assertEqual(hook("Read", file_path="/home/x/.env"), 2)
        self.assertEqual(hook("Edit", file_path="/home/x/Dev/ai-desk/aidesk/tuerhueter.py"), 2)

    def test_browser_skripte_abgelehnt(self):
        self.assertEqual(hook("mcp__claude-in-chrome__javascript_tool", text="1"), 2)
        self.assertEqual(hook("mcp__claude-in-chrome__computer", action="screenshot"), 0)

    def test_erlaubt(self):
        for befehl in ("qdbus6 org.kde.KWin /Scripting", "ls ~/Dokumente", "gtk-launch fm"):
            self.assertEqual(hook("Bash", command=befehl), 0, befehl)

    def test_kaputte_eingabe_wird_abgelehnt(self):
        r = subprocess.run(["python3", "-I", str(kopf.HUETER)], input="kein json", capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_auto_pilot_schaltet_die_rechte(self):
        an, aus = kopf.argumente("x", True), kopf.argumente("x", False)
        self.assertEqual(an[an.index("--permission-mode") + 1], "auto")
        self.assertEqual(aus[aus.index("--permission-mode") + 1], "dontAsk")

    def test_nur_schlichtes_bleibt_lokal(self):
        self.assertEqual(befehle.verstehen("mach das mail fenster zu")[0], "unbekannt")
        self.assertEqual(befehle.verstehen("kannst du mail in den vordergrund bringen")[0], "unbekannt")
        self.assertEqual(befehle.verstehen("schreib mir eine mail an sylvi")[0], "unbekannt")


if __name__ == "__main__":
    unittest.main()
