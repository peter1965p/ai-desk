"""Aus einem gesprochenen Satz wird eine Aktion: (name, wert)."""

import re
import subprocess

from . import sperre

# Gesprochener Name -> Programmeintrag (.desktop)
PROGRAMME = {
    "fm": "fm", "dateien": "fm", "dateimanager": "fm",
    "mail": "visual-death-mail", "post": "visual-death-mail",
    "netz": "visual-death-net", "browser": "visual-death-net", "internet": "visual-death-net",
    "term": "visual-death-term", "terminal": "visual-death-term",
    "writer": "libreoffice-writer", "tabelle": "libreoffice-calc", "calc": "libreoffice-calc",
    "rechner": "org.kde.kcalc",
}

# Die Spracherkennung schreibt "Krebsi" nicht immer gleich
ANREDE = re.compile(r"^\s*(?:(?:moin|hey|hallo|hi)[\s,]+)?(?:krebsi|krebs sie|krebse|krebs|crabsi)\b[\s,]*", re.I)


def anrede_abtrennen(satz: str):
    """Der Rest nach "Moin Krebsi", oder None ohne Anrede."""
    m = ANREDE.match(satz)
    return satz[m.end():].strip() if m else None


def verstehen(befehl: str):
    b = re.sub(r"[.,!?]", "", befehl.lower()).strip()
    b = re.sub(r"\b(mal|bitte|doch|eben|mir)\b\s*", "", b).strip()
    if not b:
        return ("ruf", None)
    if sperre.verboten(b):
        return ("verboten", None)
    if m := re.search(r"speicher\w*(?: das)? als (.+)", b):
        return ("speichern", m[1])
    if re.search(r"neue[sn]? (dokument|brief)", b):
        return ("neu", None)
    if re.search(r"(schreib\w* (mit|was ich)|diktat|diktier)", b) and not re.search(r"(ende|aus|stop)", b):
        return ("diktat", None)
    if re.search(r"\b(stumm|hör auf|ruhe)\b", b):
        return ("stumm", None)
    if re.search(r"\b(öffne|öffnen|mach\w*|start\w*|zeig\w*)\b", b) or b in PROGRAMME:
        for wort in b.split():
            if wort in PROGRAMME:
                return ("programm", PROGRAMME[wort])
    return ("unbekannt", b)


def starten(eintrag: str) -> None:
    # Eigene Einheit, damit das Programm weiterläuft, wenn AI Desk beendet wird
    subprocess.Popen(["systemd-run", "--user", "--collect", "--quiet", "-p", "ExitType=cgroup",
                      "gtk-launch", eintrag])
