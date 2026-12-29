"""Mikrofon -> Sätze. Läuft ganz auf dem Rechner, nichts geht ins Netz.

Vosk merkt, wann jemand einen Satz beendet hat, Whisper schreibt ihn dann
genau auf. Ohne Whisper bleibt es beim (gröberen) Text von Vosk.
"""

import array
import json
import queue
import subprocess
import threading
from pathlib import Path

from PySide6.QtCore import QThread, Signal

# vosk und faster_whisper müssen vor "uno" (writer.py) geladen sein: uno
# verbiegt import, danach scheitern ihre Abhängigkeiten.
try:
    import vosk
    VOSK_FEHLER = ""
except ImportError as fehler:
    vosk = None
    VOSK_FEHLER = str(fehler)
try:
    import faster_whisper
    import numpy
except ImportError:
    faster_whisper = None

MODELLE = Path(__file__).resolve().parent.parent / "modelle"
MODELL = MODELLE / "vosk-de"
RATE = 16000
SEKUNDE = RATE * 2  # Bytes
STICHWORTE = "Krebsi Mail Dateien Writer Terminal Browser Rechner Diktat"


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
    if vosk is None:
        return f"Die Spracherkennung (vosk) lässt sich nicht laden: {VOSK_FEHLER}"
    if not MODELL.is_dir():
        return "Das deutsche Sprachmodell fehlt noch."
    return ""


class Genau:
    """Whisper: "base" für Befehle (schnell), "small" fürs Diktat (genauer)."""

    def __init__(self):
        self.modelle = {}

    def text(self, ton: bytes, diktat: bool) -> str:
        if faster_whisper is None:
            return ""
        name = "small" if diktat else "base"
        try:
            if name not in self.modelle:
                self.modelle[name] = faster_whisper.WhisperModel(
                    name, device="cpu", compute_type="int8", cpu_threads=4,
                    download_root=str(MODELLE / "whisper"), local_files_only=True)
            werte = numpy.frombuffer(ton, dtype=numpy.int16).astype(numpy.float32) / 32768
            stuecke, _ = self.modelle[name].transcribe(
                werte, language="de", beam_size=1 if diktat else 5, temperature=0.0, without_timestamps=True,
                vad_filter=True, condition_on_previous_text=False,
                # nur Wörter vorgeben: ganze Beispielsätze erfindet er sonst bei Lärm
                hotwords=None if diktat else STICHWORTE)
            return " ".join(s.text.strip() for s in stuecke if s.no_speech_prob < 0.6).strip()
        except Exception as fehler:  # dann eben der Text von Vosk
            print(f"Whisper: {fehler}")
            return ""


class Ohr(QThread):
    satz = Signal(str)
    stille = Signal()  # einmal, wenn das Mikrofon nur Nullen liefert

    def __init__(self):
        super().__init__()
        self.diktat = False

    def run(self):
        vosk.SetLogLevel(-1)
        erkenner = vosk.KaldiRecognizer(vosk.Model(str(MODELL)), RATE)
        genau = Genau()
        befehl = ["pw-record", f"--rate={RATE}", "--channels=1", "--format=s16", "--raw"]
        if ziel := mikrofon():
            befehl.append(f"--target={ziel}")
        with subprocess.Popen(befehl + ["-"], stdout=subprocess.PIPE) as aufnahme:
            # Eigener Leser, damit nichts verloren geht, während Whisper rechnet
            schlange = queue.Queue()

            def lesen():
                while stueck := aufnahme.stdout.read(4000):
                    schlange.put(stueck)

            leser = threading.Thread(target=lesen, daemon=True)
            leser.start()
            ton = bytearray()
            gelesen, lauteste = 0, 0
            while not self.isInterruptionRequested():
                try:
                    stueck = schlange.get(timeout=0.5)
                except queue.Empty:
                    continue
                if gelesen < SEKUNDE * 5:  # die ersten fünf Sekunden prüfen
                    gelesen += len(stueck)
                    werte = array.array("h", stueck[:len(stueck) // 2 * 2])
                    lauteste = max(lauteste, max(map(abs, werte), default=0))
                    if gelesen >= SEKUNDE * 5 and lauteste <= 2:
                        self.stille.emit()
                ton += stueck
                del ton[:-SEKUNDE * 28]  # Whisper nimmt höchstens 30 Sekunden
                if erkenner.AcceptWaveform(stueck):
                    if grob := json.loads(erkenner.Result()).get("text", ""):
                        self.satz.emit(genau.text(bytes(ton), self.diktat) or grob)
                    ton.clear()
            aufnahme.terminate()
            leser.join(2)  # erst den Leser fertig werden lassen, dann die Leitung schließen
