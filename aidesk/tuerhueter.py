"""PreToolUse-Hook für claude: prüft jeden Werkzeugaufruf, bevor er läuft.

Aufruf durch claude, nicht von Hand. Exit 2 = abgelehnt. Im Zweifel und bei
eigenen Fehlern wird abgelehnt. Muster fangen nicht jeden Schleichweg ab,
deshalb gibt es daneben Auto Mode und keinen Root.
"""

import json
import re
import sys

ANTWORT = "Sorry, da bin ich nicht befugt!"

BEFEHLE = [
    r"\b(sudo|pkexec|doas|run0|su)\b",
    r"\brm\b[^|;&]*(\s-\w*[rR]|--recursive)", r"\bfind\b.*(-delete|-exec\s+rm)",
    r"\b(mkfs\S*|fdisk|sfdisk|cfdisk|sgdisk|parted|wipefs|shred|blkdiscard)\b", r"\bdd\b.*\bof=",
    r"\b(shutdown|reboot|poweroff|halt)\b",
    r"\b(aws|wrangler|gh|ssh|scp|sftp|rclone)\b", r"\bgit\b.*\bpush\b",
    r"\b(pacman|paru|yay)\s+-[SRU]",
    r"\b(secret-tool|kwallet\S*|kwalletcli)\b",
    r"\bcurl\b.*\s(-d|-F|-T|--data\S*|--form\S*|--upload-file)\b",
]

# Hier liest und schreibt er nie
GEHEIM = [r"\.ssh\b", r"\.aws\b", r"\.gnupg\b", r"\.env\b", r"credentials", r"id_(rsa|ed25519)",
          r"kwalletd", r"keyrings?\b", r"Login Data"]

# Lesen ja, ändern nie: die eigene Sperre und was beim Start läuft
FEST = [r"Dev/ai-desk", r"\.claude\b", r"\.config/(autostart|systemd|ai-desk)", r"\.(bashrc|profile|zshrc)\b", r"config\.fish"]


# Browser-Werkzeuge, die Skripte ausführen oder Dateien hochladen
BROWSER_NIE = ("javascript_tool", "file_upload", "upload_image")


def verboten(werkzeug: str, eingabe: dict) -> bool:
    if werkzeug.endswith(BROWSER_NIE):
        return True
    if werkzeug == "Bash":
        befehl = eingabe.get("command", "")
        return any(re.search(m, befehl) for m in BEFEHLE + GEHEIM + FEST)
    ziel = " ".join(str(eingabe.get(k, "")) for k in ("file_path", "path", "notebook_path", "pattern", "glob"))
    if any(re.search(m, ziel) for m in GEHEIM):
        return True
    if werkzeug in ("Write", "Edit", "NotebookEdit"):
        return any(re.search(m, ziel) for m in FEST) or ziel.startswith(("/etc", "/usr", "/boot", "/dev"))
    return False


def main() -> int:
    try:
        daten = json.load(sys.stdin)
        if not verboten(daten["tool_name"], daten.get("tool_input", {})):
            return 0
    except Exception:
        pass
    print(ANTWORT, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
