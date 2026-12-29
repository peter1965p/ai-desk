"""Mikrofon -> Sätze. Läuft ganz auf dem Rechner (Vosk), nichts geht ins Netz."""

import json
import subprocess
from pathlib import Path

from PySide6.QtCore import QThread, Signal

MODELL = Path(__file__).resolve().parent.parent / "modelle" / "vosk-de"
RATE = 16000


def mikrofon() -> str:
    """Die Logitech-Kamera, sonst das Standardmikrofon."""
    liste = subprocess.run(["pactl", "list", "short", "sources"], capture_output=True, text=True).stdout
    for zeile in liste.splitlines():
        name = zeile.split("\t")[1]
        if name.startswith("alsa_input.usb-046d"):
            return name
    return ""


def fehlt() -> str:
    """Leer, wenn zugehört werden kann, sonst der Grund."""
    try:
        import vosk  # noqa: F401
    except ImportError:
        return "Die Spracherkennung (vosk) ist noch nicht installiert."
    if not MODELL.is_dir():
        return "Das deutsche Sprachmodell fehlt noch."
    return ""


class Ohr(QThread):
    satz = Signal(str)

    def run(self):
        import vosk
        vosk.SetLogLevel(-1)
        erkenner = vosk.KaldiRecognizer(vosk.Model(str(MODELL)), RATE)
        befehl = ["pw-record", f"--rate={RATE}", "--channels=1", "--format=s16", "--raw"]
        if ziel := mikrofon():
            befehl.append(f"--target={ziel}")
        with subprocess.Popen(befehl + ["-"], stdout=subprocess.PIPE) as aufnahme:
            while not self.isInterruptionRequested():
                stueck = aufnahme.stdout.read(4000)
                if not stueck:
                    break
                if erkenner.AcceptWaveform(stueck):
                    if text := json.loads(erkenner.Result()).get("text", ""):
                        self.satz.emit(text)
            aufnahme.terminate()
