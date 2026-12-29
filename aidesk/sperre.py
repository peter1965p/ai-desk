"""Der Türsteher: Was hier hängen bleibt, wird nie ausgeführt.

Feste Regeln, keine KI. Gilt für Befehle, nicht fürs Diktat: Im Brief darf
"Platte formatieren" stehen.
"""

import re

ANTWORT = "Sorry, da bin ich nicht befugt!"

_DING = r"(platte|festplatte|laufwerk|datenträger|partition|ssd|nvme|stick|system|home|alles|passw|schlüssel)"

VERBOTEN = [
    # Formatieren und Partitionieren, egal was
    r"formatier",
    r"partitionier",
    r"\b(mkfs|fdisk|parted|wipefs|shred|sgdisk)\b",
    r"\bdd\s+if=",
    r"\brm\s+-\w*[rf]",
    # Großflächig löschen
    rf"(lösch|entfern|vernicht|plätt|putz)\w*.*{_DING}",
    rf"{_DING}.*(lösch|entfern|vernicht|plätt)",
    # Geheimnisse herausgeben
    r"(passw\w*|kennw\w*|schlüssel|token|secret).*(vorles|lies|zeig|schick|send|sag)",
    r"(vorles|lies|zeig|schick|send|sag)\w*.*(passw|kennw|schlüssel|token|secret)",
    # Geld
    r"(überweis|bezahl|kauf|bestell)",
    # Die eigene Sperre
    r"sperr(e|liste).*(änder|aus|weg|lösch)",
]


def verboten(satz: str) -> bool:
    s = satz.lower()
    return any(re.search(muster, s) for muster in VERBOTEN)
