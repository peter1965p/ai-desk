"""AI Desk: Symbol in der Leiste, Menü und ein Fenster, in dem man mitliest."""

import sys
import time
from pathlib import Path

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtGui import QActionGroup, QIcon
from PySide6.QtWidgets import (QApplication, QLineEdit, QMenu, QPlainTextEdit, QSystemTrayIcon,
                               QVBoxLayout, QWidget)

from . import befehle, hoeren, sperre
from .kopf import Kopf
from .writer import Writer

WACH = 15  # Sekunden ohne Anrede, nachdem Krebsi angesprochen wurde
GESPRAECH = 60  # nach einer Antwort von claude: so lange läuft das Gespräch weiter
SYMBOLE = Path(__file__).resolve().parent.parent / "symbole"


def symbol(name: str) -> QIcon:
    return QIcon(str(SYMBOLE / f"ai-desk-{name}.png"))


class AIDesk(QWidget):
    def __init__(self):
        super().__init__()
        self.writer = Writer()
        self.merker = QSettings("VisualDeath", "ai-desk")
        self.kopf = Kopf()
        self.kopf.schritt.connect(lambda t: self.verlauf.appendPlainText(f"  … {t}"))
        self.kopf.fertig.connect(self._kopf_fertig)
        self.ohr = None
        self.diktat = False
        self.wach_bis = 0.0
        self.gefragt = False  # nach Ruf oder Antwort ist der nächste Satz gemeint
        self.wartet = ""
        self.ende = QTimer(self, singleShot=True)  # zeigt, wann wieder "Krebsi" nötig ist
        self.ende.timeout.connect(
            lambda: self.verlauf.appendPlainText("  (Gespräch vorbei, sag wieder: Krebsi)"))

        self.setWindowTitle("AI Desk")
        self.setWindowIcon(symbol("tux"))
        self.resize(560, 380)
        self.verlauf = QPlainTextEdit(readOnly=True)
        self.eingabe = QLineEdit(placeholderText="Moin Krebsi, mach mal Dateien auf")
        self.eingabe.returnPressed.connect(self._getippt)
        kasten = QVBoxLayout(self)
        kasten.addWidget(self.verlauf)
        kasten.addWidget(self.eingabe)

        self.leiste = QSystemTrayIcon(symbol("stumm"))
        menu = QMenu()
        menu.addAction("Öffnen", self.zeigen)
        self.pilot = menu.addAction("Auto Pilot")
        self.pilot.setCheckable(True)
        self.pilot.setChecked(self.merker.value("autopilot", False, type=bool))
        self.pilot.toggled.connect(self._pilot)
        menu.addAction("Desk Hilfe", self.hilfe)
        self.stimme = menu.addAction("Voice Agent")
        self.stimme.setCheckable(True)
        self.stimme.toggled.connect(self.zuhoeren)
        mikros = menu.addMenu("Mikrofon")
        gruppe = QActionGroup(mikros)
        for wahl in hoeren.MIKROFONE:
            eintrag = mikros.addAction(wahl)
            eintrag.setCheckable(True)
            eintrag.setChecked(wahl == self._mikro())
            eintrag.triggered.connect(lambda _=False, w=wahl: self._mikro_waehlen(w))
            gruppe.addAction(eintrag)
        menu.addSeparator()
        menu.addAction("Verlassen", self.verlassen)
        self.leiste.setContextMenu(menu)
        self.leiste.activated.connect(
            lambda grund: self.zeigen() if grund == QSystemTrayIcon.Trigger else None)
        self.leiste.show()
        self.zustand("stumm")
        if self.merker.value("voice", False, type=bool):
            self.stimme.setChecked(True)

    def zustand(self, name: str):
        self.leiste.setIcon(symbol(name))
        self.leiste.setToolTip("AI Desk " + {"hoert": "hört zu", "arbeitet": "arbeitet", "stumm": "ist stumm"}[name])

    def sagen(self, text: str, melden: bool = False):
        self.verlauf.appendPlainText(f"Krebsi: {text}")
        if melden:
            self.leiste.showMessage("AI Desk", text, symbol("tux"))

    def zeigen(self):
        self.show()
        self.raise_()
        self.activateWindow()

    def hilfe(self):
        self.zeigen()
        self.sagen("Sag zum Beispiel: Moin Krebsi, mach Dateien auf. Krebsi, neues Dokument. "
                   "Krebsi, schreib mit. Krebsi, Diktat Ende. Krebsi, speichern als Brief an Sylvi.")

    def zuhoeren(self, an: bool, merken: bool = True):
        if merken:
            self.merker.setValue("voice", an)
        if an:
            if grund := hoeren.fehlt():
                self.stimme.setChecked(False)
                self.zeigen()
                self.sagen(grund)
                return
            self.ohr = hoeren.Ohr()
            self.ohr.diktat = self.diktat
            self.ohr.wahl = self._mikro()
            self.ohr.satz.connect(self.verarbeiten)
            self.ohr.stille.connect(lambda: self.sagen(
                "Das Mikrofon liefert nur Stille. Stecker einmal ziehen und neu einstecken.", melden=True))
            self.ohr.start()
            self.zustand("hoert")
        elif self.ohr:
            self.ohr.requestInterruption()
            self.ohr.wait(2000)
            self.ohr = None
            self.zustand("stumm")

    def _mikro(self) -> str:
        wahl = self.merker.value("mikrofon", "Headset")
        return wahl if wahl in hoeren.MIKROFONE else "Headset"

    def _mikro_waehlen(self, wahl: str):
        self.merker.setValue("mikrofon", wahl)
        self.sagen(f"Mikrofon: {wahl}.")
        if self.ohr:  # neu aufnehmen, mit dem anderen Gerät
            self.stimme.setChecked(False)
            self.stimme.setChecked(True)

    def _pilot(self, an: bool):
        self.merker.setValue("autopilot", an)
        self.sagen("Auto Pilot ist an: Ich darf handeln." if an else "Auto Pilot ist aus: Ich schaue nur nach.")

    def _kopf_fertig(self, text: str):
        self.zustand("hoert" if self.ohr else "stumm")
        self.wach_bis = time.monotonic() + GESPRAECH
        self.gefragt = True
        self.sagen(text, melden=True)
        self.ende.start(GESPRAECH * 1000)
        if self.wartet:  # was während der Arbeit kam, ist jetzt dran
            satz, self.wartet = self.wartet, ""
            self._auftrag(satz)

    def _diktieren(self, an: bool):
        self.diktat = an
        if self.ohr:
            self.ohr.diktat = an  # beim Diktat das genauere Modell

    def _getippt(self):
        satz = self.eingabe.text().strip()
        self.eingabe.clear()
        if satz:
            self.verarbeiten(satz)

    def verarbeiten(self, satz: str):
        befehl = befehle.anrede_abtrennen(satz)
        if self.ohr:  # zum Nachstellen: nur im Fenster, nirgends gespeichert
            self.verlauf.appendPlainText(f"  gehört: {satz}")
        if befehl is None:
            if self.diktat:  # ohne Anrede ist es Text
                self._tun(lambda: self.writer.schreiben(satz))
                return
            # Kurz nach dem Ruf zählt auch ein Satz ohne Anrede, aber nur ein klarer Befehl
            wach = time.monotonic() <= self.wach_bis
            # im Gespräch zählt jeder richtige Satz, ein kurzes "cool, danke" nicht
            gemeint = self.gefragt and len(satz.split()) >= 3
            if not wach or (not gemeint and befehle.verstehen(satz)[0] == "unbekannt"):
                return  # sonst war nicht Krebsi gemeint
            befehl = satz
        self.wach_bis = time.monotonic() + WACH
        self.gefragt = False
        self.verlauf.appendPlainText(f"Du: {satz}")
        self._tun(lambda: self.ausfuehren(*befehle.verstehen(befehl)))

    def _tun(self, was):
        vorher = "hoert" if self.ohr else "stumm"
        self.zustand("arbeitet")
        QApplication.processEvents()
        try:
            was()
        except Exception as fehler:
            self.sagen(f"Das ging schief: {fehler}", melden=True)
        finally:
            if self.kopf.beschaeftigt():
                self.zustand("arbeitet")
            else:
                self.zustand("hoert" if self.ohr and vorher == "hoert" else "stumm")

    def ausfuehren(self, name: str, wert):
        if name == "verboten":
            self.sagen(sperre.ANTWORT, melden=True)
        elif name == "ruf":
            self.gefragt = True
            self.sagen("Moin! Was soll ich tun?")
        elif name == "programm":
            befehle.starten(wert)
            self.sagen("Kommt sofort.")
        elif name == "neu":
            self.writer.neu()
            self.sagen("Neues Dokument ist offen.")
        elif name == "diktat":
            if self.writer.dok is None:
                self.writer.neu()
            self._diktieren(True)
            self.sagen("Ich schreibe mit. Zum Aufhören: Krebsi, Diktat Ende.")
        elif name == "speichern":
            self.sagen(f"Gespeichert: {self.writer.speichern(wert)}")
        elif name == "stumm":
            self.stimme.setChecked(False)
            self._diktieren(False)
            self.sagen("Ich bin stumm.")
        elif name == "diktat_ende":
            self._diktieren(False)
            self.sagen("Diktat beendet.")
        elif name == "abbrechen":
            self.wartet = ""
            self.kopf.abbrechen()
        else:
            self._auftrag(wert)

    def _auftrag(self, satz: str):
        if self.kopf.beschaeftigt():
            self.wartet = satz
            self.sagen("Mach ich danach. Zum Abbrechen: Krebsi, stopp.")
        else:
            self.sagen("Bin dran." if self.pilot.isChecked() else "Ich schaue nach. Zum Handeln brauche ich den Auto Pilot.")
            self.kopf.fragen(satz, self.pilot.isChecked())

    def verlassen(self):
        self.kopf.abbrechen()
        self.zuhoeren(False, merken=False)
        QApplication.quit()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("AI Desk")
    app.setDesktopFileName("ai-desk")
    app.setQuitOnLastWindowClosed(False)
    fenster = AIDesk()
    fenster.zeigen()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
