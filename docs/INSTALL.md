# Installation · Fozzys Media Organizer 3.2 Beta 5

[GitHub Releases](https://github.com/grimpfl-cloud/Fozzys-Media-Organizer/releases/tag/v3.2.0-beta.5) · [English](#english) · [Handbuch](Handbuch.md)

Wähle unter **Assets** das Paket für dein System. **Source code** und **Code → Download ZIP** liefern Quellcode ohne EXE. Beide Startpakete sind unsigniert. Du kannst den SHA-256-Wert mit `SHA256SUMS.txt` im Release vergleichen. Teste zunächst eine Kopie deines Fotoordners. Direktes Löschen ist endgültig.

## CachyOS

Für x86_64 im Downloadordner im Terminal ausführen. Überspringe die erste Zeile, wenn Flatpak schon installiert ist.

```bash
sudo pacman -S --needed flatpak
flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak install --user ./Fozzys-Media-Organizer-3.2.0-beta.5-Linux-x86_64.flatpak
flatpak run io.github.grimpfl_cloud.FozzysMediaOrganizer
```

Die GNOME-Laufzeit wird auch unter KDE Plasma verwendet. Bestätige beim ersten Start den Download der Medienbibliotheken von PyPI (rund 110 MB zusätzlich zur Laufzeit). Nach der SHA-256-Prüfung öffnet sich die Oberfläche lokal im Standardbrowser. Ein erneuter Start über das App-Menü öffnet dieselbe Sitzung. Beim Schließen des Tabs läuft sie im Hintergrund weiter. **Beenden** beendet auch den lokalen Dienst.

Die App hat Schreibzugriff auf Bilder, Videos und eingebundene Laufwerke unter `/mnt`, `/media` und `/run/media`. Binde eine Synology-Freigabe z. B. unter `/mnt/NAS` ein. Verwende den lokalen Pfad, keine smb-URL. Weitere Ordner kannst du in den KDE-Flatpak-Berechtigungen freigeben. Änderungen an Originaldateien wirken auch auf das NAS.

Daten und geprüfte Updates liegen unter `~/.var/app/io.github.grimpfl_cloud.FozzysMediaOrganizer/data/fozzys-media-organizer/`. Für ein Update die App schließen und den Installationsbefehl mit dem Pfad zum neuen Flatpak wiederholen.

## Windows x64

Entpacke `Fozzys-Media-Organizer-3.2.0-beta.5-Windows-x64.zip` in einen neuen beschreibbaren Ordner. **Einrichten.cmd** lädt einmalig Python, WebView2Loader und Medienbibliotheken von Python.org, NuGet und PyPI. Nach der Prüfung startet die App. Später reicht **Fozzys Media Organizer.exe**. Die Microsoft Edge WebView2 Runtime muss installiert sein. Bei einem bereits vollständig gebauten Offlinepaket ohne Einrichten.cmd kannst du direkt die EXE öffnen.

Ab Windows 3.2 Beta 3 installiert **Jetzt aktualisieren** ein ausgewähltes Update und startet die App neu. Beende vorher alle Aufträge. Unter `Daten/Updates/Backup-…/previous` liegen die gesicherten Programmdateien sowie Kopien der Datenbank und Einstellungen. Die App behält die Quarantäne am bisherigen Ort. Nach einem Startfehler versucht sie die vorherigen Programmdateien wiederherzustellen. Bei geänderten Laufzeitabhängigkeiten ist eine separate Einrichtung erforderlich. **Herunterladen** speichert nur das ZIP. Unter Linux installierst du das Flatpak weiterhin manuell.

Beim Wechsel von Beta 2 und älter die App beenden und den bisherigen Ordner sichern. Kopiere bei Bedarf den gesamten alten Ordner `Daten` vor dem ersten Start in den neuen Programmordner, um den Quarantäneverlauf zu behalten. Die Quarantänedateien müssen an ihren bisherigen Orten bleiben.

## Optionaler Eigenbau aus dem Quellcode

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

Der letzte Befehl lädt die benötigten Komponenten und erstellt unter `dist` die Datei `Fozzys-Media-Organizer-3.2.0-beta.5-Windows-x64.zip` sowie eine Prüfsummendatei mit der Endung `.sha256`.

## 3. Portable App starten

Entpacke das **Windows-ZIP** vollständig in einen eigenen beschreibbaren Ordner. Lass den Unterordner `App` neben **Fozzys Media Organizer.exe** liegen. Starte die EXE per Doppelklick. Teste mit Kopien, bevor du dein Archiv bearbeitest. **Quelle löschen** entfernt Dateien endgültig.

## Wenn etwas schiefgeht

- **py wird nicht erkannt** – Prüfe die Installation des Python-Launchers und öffne PowerShell erneut.
- **build.py fehlt** – Prüfe mit `Get-ChildItem`, ob du im richtigen Unterordner bist. Ein fertiges Windows-Paket musst du nicht erneut bauen.
- **Ziel bereits vorhanden** – Sichere den bisherigen Ordner `dist` durch Umbenennen oder entpacke den Quellcode in einen neuen Ordner.
- **Prüfsummenfehler** – Brich ab und verwende eine frisch entpackte Projektkopie. Lass die Prüfsummenprüfung aktiviert.

## English

[Download the release](https://github.com/grimpfl-cloud/Fozzys-Media-Organizer/releases/tag/v3.2.0-beta.5). Choose the Windows ZIP or Linux Flatpak under Assets. Source archives do not include an EXE.

From Windows 3.2 Beta 3, **Update now** installs a compatible package and restarts the app. Finish media tasks first. Backups of affected program files, settings and the database are in `Daten/Updates/Backup-…/previous`. Quarantine stays in place. If startup fails, the updater attempts to restore the previous program files. Changed runtime dependencies require a fresh setup. **Download** only saves the package. Linux continues to use manual Flatpak installation.

**Windows** · Extract the entire ZIP into a new writable directory. Run **Einrichten.cmd** once to install verified dependencies. Afterwards open the EXE. WebView2 is required.

**CachyOS** · Run the [commands above](#cachyos) from Downloads. Accept the initial media library download. Launch again to reopen the same session after closing the tab. Use **Quit** to stop the local browser service. Mount network shares under /mnt. The app can modify files in your Pictures and Videos directories and mounted media. Test with copies first.

### Optional Windows build from source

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
