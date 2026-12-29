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
PAUSE = 1.2  # Sekunden Ruhe nach Vosk, bis ein Satz als fertig gilt (Denkpausen)
STICHWORTE = "Krebsi Glassdoor Indeed LinkedIn Instaffo VD-Net Netz nach vorne Mail Dateien Writer Terminal Browser Rechner Diktat"


MIKROFONE = {"Headset": "Jabra", "Kamera": "usb-046d"}  # Menütext -> Teil des Gerätenamens


def mikrofon(wahl: str = "Headset") -> str:
    """Das gewählte Mikrofon, sonst das andere, sonst das Standardmikrofon."""
    liste = subprocess.run(["pactl", "list", "short", "sources"], capture_output=True, text=True).stdout
    namen = [z.split("\t")[1] for z in liste.splitlines()]
    for teil in [MIKROFONE[wahl]] + list(MIKROFONE.values()):
        for name in namen:
            if name.startswith("alsa_input.") and teil in name:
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
    """Whisper "small": "base" war schneller, hat aber zu viel verhört."""

    def __init__(self):
        self.modell = None
        self.schloss = threading.Lock()

    def laden(self):
        with self.schloss:
            if faster_whisper is not None and self.modell is None:
                self.modell = faster_whisper.WhisperModel(
                    "small", device="cpu", compute_type="int8", cpu_threads=4,
                    download_root=str(MODELLE / "whisper"), local_files_only=True)

    def text(self, ton: bytes, diktat: bool) -> str:
        if faster_whisper is None:
            return ""
        try:
            self.laden()
            werte = numpy.frombuffer(ton, dtype=numpy.int16).astype(numpy.float32) / 32768
            stuecke, _ = self.modell.transcribe(
                werte, language="de", beam_size=1 if diktat else 3, temperature=0.0, without_timestamps=True,
                vad_filter=True, condition_on_previous_text=False,
                # nur Wörter vorgeben: ganze Beispielsätze erfindet er sonst bei Lärm
                hotwords=None if diktat else STICHWORTE)
            return " ".join(s.text.strip() for s in stuecke if s.no_speech_prob < 0.6).strip()
        except Exception as fehler:  # dann eben der Text von Vosk
            print(f"Whisper: {fehler}")
            return ""


class Sammler:
    """Fügt Vosks Bruchstücke zusammen, bis wirklich Ruhe ist."""

    def __init__(self):
        self.stuecke, self.ruhe = [], 0

    def dazu(self, fertig: str, laufend: str, laenge: int) -> str:
        """Je Tonstück aufrufen. Liefert den ganzen Satz, sobald er zu Ende ist."""
        if fertig:
            self.stuecke.append(fertig)
        if fertig or laufend:
            self.ruhe = 0
            return ""
        self.ruhe += laenge
        if not self.stuecke or self.ruhe < SEKUNDE * PAUSE:
            return ""
        satz, self.stuecke = " ".join(self.stuecke), []
        return satz


class Ohr(QThread):
    satz = Signal(str)
    stille = Signal()  # einmal, wenn das Mikrofon nur Nullen liefert

    def __init__(self):
        super().__init__()
        self.diktat = False
        self.wahl = "Headset"

    def run(self):
        vosk.SetLogLevel(-1)
        erkenner = vosk.KaldiRecognizer(vosk.Model(str(MODELL)), RATE)
        # höchstens 8 s auf den Anfang warten, PAUSE Ruhe am Ende, 25 s am Stück
        if hasattr(erkenner, "SetEndpointerDelays"):
            erkenner.SetEndpointerDelays(8, PAUSE, 25)
        genau = Genau()
        # nebenbei laden, damit der erste Satz nicht darauf wartet
        threading.Thread(target=genau.laden, daemon=True).start()
        befehl = ["pw-record", f"--rate={RATE}", "--channels=1", "--format=s16", "--raw"]
        if ziel := mikrofon(self.wahl):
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
            sammler = Sammler()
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
                fertig = laufend = ""
                if erkenner.AcceptWaveform(stueck):
                    fertig = json.loads(erkenner.Result()).get("text", "")
                else:
                    laufend = json.loads(erkenner.PartialResult()).get("partial", "")
                if grob := sammler.dazu(fertig, laufend, len(stueck)):
                    self.satz.emit(genau.text(bytes(ton), self.diktat) or grob)
                    ton.clear()
                elif not sammler.stuecke and not laufend:
                    del ton[:-SEKUNDE * 2]  # Stille nicht ansammeln, den Satzanfang behalten
            aufnahme.terminate()
            leser.join(2)  # erst den Leser fertig werden lassen, dann die Leitung schließen
