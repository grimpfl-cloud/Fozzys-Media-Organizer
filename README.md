<img src="docs/logo.svg" width="72" alt="Fozzys logo">

# Fozzys Media Organizer

**3.2 Beta 5 · Windows x64 und CachyOS / Linux x86_64 · Deutsch / English**

Finde identische Fotos und Videos unabhängig vom Dateinamen, vergleiche lokale Ordner mit deinem NAS und sortiere fehlende Aufnahmen nach Jahr. Erkannte Live Photos bleiben bei der Videosuche außen vor.

In der Schnellauswahl und unter „Eigene Auswahl“ kannst du vor der Vorschau „Nur Fotos“, „Nur Videos“ oder „Fotos & Videos“ wählen. Nach einem Wechsel musst du die Vorschau neu erstellen.

## [Download auf GitHub](https://github.com/grimpfl-cloud/Fozzys-Media-Organizer/releases/tag/v3.2.0-beta.5)

| System | Unter „Assets“ auswählen | Erster Start |
|---|---|---|
| Windows x64 | `…-Windows-x64.zip` | Vollständig entpacken, **Einrichten.cmd** ausführen, später die EXE öffnen |
| CachyOS / Linux x86_64 | `…-Linux-x86_64.flatpak` | [Flatpak installieren](docs/INSTALL.md#cachyos), im App-Menü starten |

**Source code** und **Code → Download ZIP** enthalten den Quellcode. Die fertigen Startpakete laden einmalig geprüfte Komponenten aus dem Internet. Danach kannst du deine Medien offline bearbeiten.

[Installation](docs/INSTALL.md) · [Handbuch](docs/Handbuch.md) · [English instructions](docs/INSTALL.md#english) · [English guide](docs/Guide.md) · [Changelog](CHANGELOG.md) · [Safety](SECURITY.md) · [Build](docs/Release.md)

![Compare two generated sample pictures in the German interface](docs/compare.png)

**Windows ab Beta 3** · Unter **Updates → Stabil + Beta → Jetzt prüfen** kannst du künftige kompatible Pakete mit **Jetzt aktualisieren** installieren. Beim Umstieg von älteren Versionen einmalig [die Anleitung](docs/INSTALL.md) beachten.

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
- Optional GitHub release checks and checksum-verified package downloads, disabled by default

## Development

See [Windows setup and build](docs/INSTALL.md#english) for the complete PowerShell commands. The public GitHub Actions workflow runs tests and builds the app. The release job publishes the Windows starter and Linux Flatpak after both builds pass.

[MIT](LICENSE) applies to original project files. See [Third-party review](THIRD_PARTY.md) before distributing binaries. This beta is unsigned. Windows and SMB acceptance tests remain open.
