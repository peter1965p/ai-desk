"""Diktat in LibreOffice Writer über die UNO-Schnittstelle (keine Tastatur-Tricks)."""

import subprocess
import time
from pathlib import Path

import uno
from com.sun.star.beans import PropertyValue

ROHR = "aidesk"


class Writer:
    def __init__(self):
        self.dok = None

    def _verbinden(self):
        lokal = uno.getComponentContext()
        finder = lokal.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", lokal)
        url = f"uno:pipe,name={ROHR};urp;StarOffice.ComponentContext"
        try:
            return finder.resolve(url)
        except Exception:
            subprocess.Popen(["systemd-run", "--user", "--collect", "--quiet", "-p", "ExitType=cgroup",
                              "soffice", f"--accept=pipe,name={ROHR};urp;", "--nologo", "--norestore"])
        for _ in range(60):
            time.sleep(0.5)
            try:
                return finder.resolve(url)
            except Exception:
                pass
        raise RuntimeError("Writer antwortet nicht. Ist LibreOffice schon offen? Dann bitte einmal schließen.")

    def neu(self):
        kontext = self._verbinden()
        desktop = kontext.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", kontext)
        self.dok = desktop.loadComponentFromURL("private:factory/swriter", "_blank", 0, ())

    def _ende(self):
        if self.dok is None:
            self.neu()
        text = self.dok.getText()
        return text, text.createTextCursorByRange(text.getEnd())

    def schreiben(self, satz: str):
        text, stelle = self._ende()
        if satz.lower().strip(" .!,") == "neuer absatz":
            text.insertControlCharacter(stelle, 0, False)  # 0 = Absatzumbruch
        elif satz:
            vorher = text.getString()
            abstand = " " if vorher and not vorher[-1].isspace() else ""
            text.insertString(stelle, abstand + satz[0].upper() + satz[1:], False)

    def speichern(self, name: str) -> Path:
        if self.dok is None:
            raise RuntimeError("Es ist noch kein Dokument offen.")
        sauber = "".join(z for z in name if z.isalnum() or z in " -_").strip().title() or "Diktat"
        ziel = Path.home() / "Dokumente" / f"{sauber}.odt"
        nummer = 2
        while ziel.exists():  # nie etwas überschreiben
            ziel = ziel.with_name(f"{sauber} {nummer}.odt")
            nummer += 1
        egal = PropertyValue()
        egal.Name, egal.Value = "Overwrite", False
        self.dok.storeToURL(ziel.as_uri(), (egal,))
        return ziel
