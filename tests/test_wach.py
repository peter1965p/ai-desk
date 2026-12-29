import os
import subprocess
import tempfile
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
PROBE = """
from PySide6.QtWidgets import QApplication
a = QApplication([])
from aidesk import app, befehle
gestartet = []
befehle.starten = gestartet.append
f = app.AIDesk()
f.verarbeiten("Mach mal bitte Mail auf")
f.verarbeiten("Moin Krebsi")
f.verarbeiten("Mach mal bitte Mail auf")
f.verarbeiten("ja ist ja cool")
f.wach_bis = 0
f.verarbeiten("Mach mal bitte Dateien auf")
auftraege = []
f.kopf.fragen = lambda s, pilot: auftraege.append(s)
f.verarbeiten("Moin Krebsi")
f.verarbeiten("Bring mal bitte nett nach vorne")
f.verarbeiten("und noch ein Satz Gerede")
f._kopf_fertig("Erledigt.")
f.verarbeiten("cool, danke")
f.verarbeiten("und such mir da Jobs")
print(gestartet, auftraege)
"""


class Wach(unittest.TestCase):
    def test_folgebefehl_ohne_anrede(self):
        venv = WURZEL / "venv" / "bin" / "python"
        python = str(venv) if venv.exists() else "python3"
        with tempfile.TemporaryDirectory() as leer:  # nie die echten Einstellungen (Mikro an!)
            e = subprocess.run([python, "-c", PROBE], cwd=WURZEL, capture_output=True, text=True,
                               env={**os.environ, "QT_QPA_PLATFORM": "offscreen", "XDG_CONFIG_HOME": leer})
        self.assertEqual(e.stdout.strip(), "['visual-death-mail'] ['Bring mal bitte nett nach vorne', 'und such mir da Jobs']", e.stderr)


if __name__ == "__main__":
    unittest.main()
