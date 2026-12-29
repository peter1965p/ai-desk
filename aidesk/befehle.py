"""Aus einem gesprochenen Satz wird eine Aktion: (name, wert)."""

import re
import subprocess

from . import sperre

# Gesprochener Name -> Programmeintrag (.desktop)
PROGRAMME = {
    "fm": "fm", "efem": "fm", "dateien": "fm", "dateimanager": "fm",
    "mail": "visual-death-mail", "post": "visual-death-mail",
    "netz": "visual-death-net", "browser": "visual-death-net", "internet": "visual-death-net",
    "term": "visual-death-term", "terminal": "visual-death-term",
    "writer": "libreoffice-writer", "tabelle": "libreoffice-calc", "calc": "libreoffice-calc",
    "rechner": "org.kde.kcalc",
}

# "Krebsi" kennt das Sprachmodell nicht: Es hört "Krebs sie", "Krebs die", "Krebse" ...
ANREDE = re.compile(r"^\s*(?:(?:so|also|ja|okay|ok|ähm|äh|na|und|moin|morgen|hey|hallo|hi)\b[\s,.!]+){0,3}(?:krebsi|crabsi|krebs[ey]?(?:\s+(?:sie|die|wie|ii?)\b)?)\b[\s,]*", re.I)


def anrede_abtrennen(satz: str):
    """Der Rest nach "Moin Krebsi", oder None ohne Anrede."""
    m = ANREDE.match(satz)
    return satz[m.end():].strip() if m else None


def verstehen(befehl: str):
    b = re.sub(r"[.,!?]", "", befehl.lower()).strip(" -")
    b = re.sub(r"\b(mal|bitte|doch|eben|mir)\b\s*", "", b).strip()
    if not b:
        return ("ruf", None)
    if sperre.verboten(b):
        return ("verboten", None)
    if m := re.search(r"speicher\w*(?: das)? als (.+)", b):
        return ("speichern", m[1])
    if re.search(r"neue[sn]? (dokument|brief)", b):
        return ("neu", None)
    if re.search(r"diktat.*\b(ende|aus|stopp?)\b", b):
        return ("diktat_ende", None)
    if re.fullmatch(r"(?:stopp?|abbrechen|brich ab|halt)", b):
        return ("abbrechen", None)
    if re.search(r"^(schreib\w* (mit|was ich)|diktat|diktier)", b):
        return ("diktat", None)
    if re.search(r"^(?:sei )?(stumm|hör auf|ruhe)$", b):
        return ("stumm", None)
    # Nur der schlichte Fall wird sofort erledigt, alles Weitere macht claude
    if m := re.fullmatch(r"(?:(?:öffne|starte|mach|zeig)\w* )?(?:(?:die|den|das|meine[n]?) )?(\w+)(?: (?:auf|an))?", b):
        if m[1] in PROGRAMME:
            return ("programm", PROGRAMME[m[1]])
    return ("unbekannt", befehl.strip())


def starten(eintrag: str) -> None:
    # Eigene Einheit, damit das Programm weiterläuft, wenn AI Desk beendet wird
    subprocess.Popen(["systemd-run", "--user", "--collect", "--quiet", "-p", "ExitType=cgroup",
                      "gtk-launch", eintrag])
