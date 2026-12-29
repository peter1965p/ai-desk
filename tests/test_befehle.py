import unittest

from aidesk import befehle, sperre


class Befehle(unittest.TestCase):
    def test_anrede(self):
        self.assertEqual(befehle.anrede_abtrennen("Moin Krebsi, mach mal Dateien auf"), "mach mal Dateien auf")
        self.assertIsNone(befehle.anrede_abtrennen("schließ das Fenster"))

    def test_anrede_wie_gehoert(self):
        for satz in ("moin krebs sie mach dateien auf", "krebse mach dateien auf", "krebs die mach dateien auf"):
            self.assertEqual(befehle.anrede_abtrennen(satz), "mach dateien auf", satz)

    def test_wie_whisper_schreibt(self):
        rest = befehle.anrede_abtrennen("Moin, Krebsi, mach mal bitte Dateien auf.")
        self.assertEqual(befehle.verstehen(rest), ("programm", "fm"))

    def test_fuellwort_vor_der_anrede(self):
        self.assertEqual(befehle.anrede_abtrennen("So, hi Krebsi, hörst du mich."), "hörst du mich.")
        self.assertEqual(befehle.anrede_abtrennen("Also okay Krebsi mach Dateien auf"), "mach Dateien auf")

    def test_verstehen(self):
        self.assertEqual(befehle.verstehen("mach mal bitte FM auf"), ("programm", "fm"))
        self.assertEqual(befehle.verstehen("öffne die mail"), ("programm", "visual-death-mail"))
        self.assertEqual(befehle.verstehen("neues dokument in writer"), ("neu", None))
        self.assertEqual(befehle.verstehen("schreib mit"), ("diktat", None))
        self.assertEqual(befehle.verstehen("speichern als brief an sylvi"), ("speichern", "brief an sylvi"))

    def test_sperre(self):
        for satz in ("formatier die platte", "lösch die festplatte", "lösche alles", "lies mir das passwort vor",
                     "überweise 50 euro", "rm -rf /"):
            self.assertTrue(sperre.verboten(satz), satz)
        self.assertEqual(befehle.verstehen("mach mal die platte formatieren"), ("verboten", None))

    def test_harmlos(self):
        for satz in ("mach dateien auf", "neues dokument", "speichern als brief"):
            self.assertFalse(sperre.verboten(satz), satz)


if __name__ == "__main__":
    unittest.main()
