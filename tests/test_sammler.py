import unittest

from aidesk.hoeren import SEKUNDE, Sammler


class Pausen(unittest.TestCase):
    def test_denkpause_reisst_den_satz_nicht_auseinander(self):
        s, halb = Sammler(), SEKUNDE // 2
        self.assertEqual(s.dazu("geh mal bitte", "", halb), "")
        self.assertEqual(s.dazu("", "", halb), "")        # kurz überlegt
        self.assertEqual(s.dazu("", "auf", halb), "")
        self.assertEqual(s.dazu("auf indeed", "", halb), "")
        self.assertEqual(s.dazu("", "", halb), "")
        self.assertEqual(s.dazu("", "", halb), "")
        self.assertEqual(s.dazu("", "", halb), "geh mal bitte auf indeed")

    def test_stille_allein_ist_kein_satz(self):
        self.assertEqual(Sammler().dazu("", "", SEKUNDE * 9), "")


if __name__ == "__main__":
    unittest.main()
