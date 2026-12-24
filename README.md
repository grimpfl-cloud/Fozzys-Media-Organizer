<img src="docs/logo.svg" width="72" alt="Fozzys logo">

# Fozzys Media Organizer

**3.1 Beta 2 · Windows x64 · Deutsch / English · Portable**

Find identical photos and videos even after renaming, compare local and NAS folders and move missing files into year folders. Detected Apple Live Photos stay outside the results. Processing runs on your PC.

[Installation · Windows](docs/INSTALL.md) · [Deutsches Handbuch](docs/Handbuch.md) · [English guide](docs/Guide.md) · [Release notes](CHANGELOG.md) · [Safety](SECURITY.md) · [Build and release](docs/Release.md)

**Keine EXE im Download?** Die [Beta 2](https://github.com/grimpfl-cloud/Fozzys-Media-Organizer/releases/tag/v3.1.0-beta.2) enthält auf GitHub nur den Quellcode. Mit der [Windows-Anleitung](docs/INSTALL.md) erstellst du daraus die portable App.

**No EXE in the download?** [Beta 2](https://github.com/grimpfl-cloud/Fozzys-Media-Organizer/releases/tag/v3.1.0-beta.2) is a source release. Follow the [Windows build instructions](docs/INSTALL.md#english) to create the portable app.

![Compare two generated sample pictures in the German interface](docs/compare.png)

## Erste Schritte

1. Das selbst erstellte Windows-ZIP vollständig in einen beschreibbaren Ordner entpacken. **Fozzys Media Organizer.exe** starten. Windows x64 mit Microsoft Edge WebView2 Runtime erforderlich.
2. Mit einer Kopie eines kleinen Fotoordners testen. **Ordner wählen → Scan starten → Identisch** zeigt die Vergleichsansicht. Der Papierkorb verschiebt in Quarantäne.
3. Für einen Abgleich mit dem Archiv **Nach Jahr sortieren → Eigene Auswahl** öffnen. Quellordner und Zielordner angeben. Für das Jahr ist „Dateidatum“ vorausgewählt. Vorschau erstellen und die beiden unterstrichenen Pfade vergleichen.

**Direkt löschen** und **Quelle löschen** sind endgültig. Vor dem Arbeiten am Originalbestand eine unabhängige Sicherung prüfen.

## Quick start

Extract the entire Windows package to a writable folder and launch **Fozzys Media Organizer.exe**. Select **EN** at the top. Test with disposable copies before working on an archive. Use **Choose folder → Start scan → Identical** to compare duplicates. The trash icon quarantines a file. **Delete permanently** and **Delete source** bypass the Recycle Bin.

![English preview with source, destination and action](docs/preview.png)

## Features

- Exact duplicates, separate similarity suggestions, quarantine and restore
- Folder and file sizes, duplicate counts and CSV reports
- Photos and videos grouped by year, with source subfolders preserved
- Byte comparison before removing a duplicate, plus guards against links and changed files
- Optional GitHub release checks and checksum-verified ZIP downloads, disabled by default

## Development

See [Windows setup and build](docs/INSTALL.md#english) for the complete PowerShell commands. The public GitHub Actions workflow runs tests and builds the app. Only private repositories upload temporary artifacts.

[MIT](LICENSE) applies to original project files. See [Third-party review](THIRD_PARTY.md) before distributing binaries. This beta is unsigned. Windows and SMB acceptance tests remain open.
