import os
import subprocess
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent


class Start(unittest.TestCase):
    def test_hoeren_nach_allen_imports(self):
        """Die ganze App laden (samt uno), dann muss das Zuhören noch gehen."""
        python = WURZEL / "venv" / "bin" / "python"
        if not python.exists():
            self.skipTest("keine venv")
        ergebnis = subprocess.run(
            [str(python), "-c", "from aidesk import app, hoeren; print(hoeren.fehlt() or 'bereit')"],
            cwd=WURZEL, capture_output=True, text=True, env={**os.environ, "QT_QPA_PLATFORM": "offscreen"})
        self.assertEqual(ergebnis.stdout.strip(), "bereit", ergebnis.stderr)


if __name__ == "__main__":
    unittest.main()
