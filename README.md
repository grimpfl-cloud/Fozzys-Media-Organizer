<img src="docs/logo.svg" width="72" alt="Fozzys logo">

# Fozzys Media Organizer

**3.1 Beta 2 · Windows x64 · Deutsch / English · Portable**

Find identical photos and videos even after renaming, compare local and NAS folders and move missing files into year folders. Detected Apple Live Photos stay outside the results. Processing runs on your PC.

[Deutsches Handbuch](docs/Handbuch.md) · [English guide](docs/Guide.md) · [Release notes](CHANGELOG.md) · [Safety](SECURITY.md) · [Build and release](docs/Release.md)

![Compare two generated sample pictures in the German interface](docs/compare.png)

## Erste Schritte

1. Das Windows-ZIP vollständig in einen beschreibbaren Ordner entpacken. **Fozzys Media Organizer.exe** starten. Windows x64 mit Microsoft Edge WebView2 Runtime erforderlich.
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

The source archive excludes the runtime and private data. Use Windows x64 with Python 3.12 x64. In a clean virtual environment run

```powershell
python -m pip install ziglang==0.13.0
python -m pip install --no-deps --require-hashes -r requirements.txt
python -m unittest discover -s tests -v
python build.py
```

The build produces a portable ZIP and SHA-256 file under `dist`. A second build requires a fresh output directory. GitHub Actions runs tests and packages a temporary artifact. It does not publish releases.

[MIT](LICENSE) applies to original project files. See [Third-party review](THIRD_PARTY.md) before distributing binaries. This beta is unsigned. Windows and SMB acceptance tests remain open.
