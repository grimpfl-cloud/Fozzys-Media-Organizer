# Windows-Installation · Fozzys Media Organizer

[English](#english) · [Handbuch](Handbuch.md) · [Beta 2 auf GitHub](https://github.com/grimpfl-cloud/Fozzys-Media-Organizer/releases/tag/v3.1.0-beta.2)

## Was soll ich herunterladen?

| Ziel | Vorgehen |
|---|---|
| Programm ansehen | Öffne das [Handbuch mit Screenshots](Handbuch.md). Du brauchst keinen Download. |
| Programm starten | Wenn du bereits ein ZIP mit der Endung `-Windows-x64.zip` hast, gehe direkt zu Schritt 3. |
| EXE aus Beta 2 erstellen | [Quellcode der Beta 2 als ZIP laden](https://github.com/grimpfl-cloud/Fozzys-Media-Organizer/archive/refs/tags/v3.1.0-beta.2.zip) und bei Schritt 1 beginnen. |

Unter **Releases → Assets** gibt es für diese Beta nur Quellcode. **Code → Download ZIP** liefert den Stand des ausgewählten Branches. Dieser kann vom Release abweichen. Auch ein erfolgreicher Lauf unter **Actions** stellt in diesem öffentlichen Projekt kein Windows-ZIP bereit.

## 1. Windows vorbereiten

Du brauchst Windows x64, Internetzugang für den Build und die [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/) zum Starten der App. Für ein bereits fertiges Windows-Paket brauchst du kein zusätzliches Python.

1. Installiere Python 3.12 für Windows x64 mit dem Python-Launcher. Auf der [Python-Downloadseite](https://www.python.org/downloads/release/python-31210/) heißt die passende Datei **Windows installer (64-bit)**.
2. Entpacke das Quellcode-ZIP vollständig in einen kurzen, beschreibbaren Pfad. Öffne den Unterordner, in dem `build.py` und `requirements.txt` nebeneinander liegen.
3. Rechtsklick auf eine freie Stelle im Ordner → **Im Terminal öffnen**. Wähle **PowerShell**. Prüfe mit `py -3.12 --version`, ob Python 3.12 erkannt wird.

## 2. EXE und Windows-ZIP erstellen

Führe jede Zeile einzeln aus. Warte jeweils auf das Ende. Bei einem Fehler anhalten. Nach den Tests muss **OK** erscheinen. Die virtuelle Umgebung wird direkt verwendet und muss nicht aktiviert werden.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install ziglang==0.13.0
.\.venv\Scripts\python.exe -m pip install --no-deps --require-hashes -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe build.py
```

Der letzte Befehl lädt die benötigten Komponenten und erstellt unter `dist` die Datei `Fozzys-Media-Organizer-3.1.0-beta.2-Windows-x64.zip` sowie eine Prüfsummendatei mit der Endung `.sha256`.

## 3. Portable App starten

Entpacke das **Windows-ZIP** vollständig in einen eigenen beschreibbaren Ordner. Lass den Unterordner `App` neben **Fozzys Media Organizer.exe** liegen. Starte die EXE per Doppelklick. Teste mit Kopien, bevor du dein Archiv bearbeitest. **Quelle löschen** entfernt Dateien endgültig.

## Wenn etwas schiefgeht

- **py wird nicht erkannt** – Prüfe die Installation des Python-Launchers und öffne PowerShell erneut.
- **build.py fehlt** – Prüfe mit `Get-ChildItem`, ob du im richtigen Unterordner bist. Ein fertiges Windows-Paket musst du nicht erneut bauen.
- **Ziel bereits vorhanden** – Sichere den bisherigen Ordner `dist` durch Umbenennen oder entpacke den Quellcode in einen neuen Ordner.
- **Prüfsummenfehler** – Brich ab und verwende eine frisch entpackte Projektkopie. Lass die Prüfsummenprüfung aktiviert.

## English

[Download the Beta 2 source ZIP](https://github.com/grimpfl-cloud/Fozzys-Media-Organizer/archive/refs/tags/v3.1.0-beta.2.zip). GitHub’s **Source code** archives contain no EXE. **Code → Download ZIP** follows the selected branch. The public Actions workflow does not upload Windows artifacts. If you already have the portable Windows ZIP, skip to step 4.

1. Install [Python 3.12 for Windows x64](https://www.python.org/downloads/release/python-31210/) with the Python launcher. Choose **Windows installer (64-bit)**. The build needs internet access.
2. Extract the source archive. Open PowerShell in the folder containing both `build.py` and `requirements.txt`. Check `py -3.12 --version`.
3. Run the commands below one at a time. Stop on errors. Wait for **OK** from the tests before building. For another build, rename the previous `dist` directory first.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install ziglang==0.13.0
.\.venv\Scripts\python.exe -m pip install --no-deps --require-hashes -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe build.py
```

4. Extract the entire `-Windows-x64.zip` from `dist` to a separate writable folder. Keep the `App` directory beside **Fozzys Media Organizer.exe** and launch the EXE. The [WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/) is required. Test with copies first. **Delete source** is permanent. See the [illustrated guide](Guide.md).
