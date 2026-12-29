# AI Desk

Den Rechner per Stimme steuern. Du sagst „Moin Krebsi, …“ und siehst zu.

| Datei | Aufgabe |
|---|---|
| `aidesk/sperre.py` | der Türsteher: was nie ausgeführt wird |
| `aidesk/befehle.py` | aus einem Satz wird eine Aktion |
| `aidesk/writer.py` | Diktat in LibreOffice Writer |
| `aidesk/hoeren.py` | Mikrofon und Spracherkennung |
| `aidesk/app.py` | Symbol in der Leiste, Menü, Fenster |
| `aidesk/kopf.py` | alles Weitere geht an das installierte `claude` |
| `aidesk/tuerhueter.py` | prüft jeden Werkzeugaufruf von `claude` |

## Auto Pilot

Aus (Standard): Krebsi schaut nur nach. An: Er handelt, mit dem Auto Mode von Claude Code.

Immer gesperrt: sudo, rekursives Löschen, Formatieren, Neustart, AWS, ssh, push, Schlüsselablagen
und Änderungen an AI Desk selbst. Die Sperre arbeitet mit Mustern und fängt nicht jeden
Schleichweg ab. Was im Raum gesprochen wird, hört das Mikrofon mit: Voice Agent und Auto Pilot
nur anlassen, wenn das in Ordnung ist.
