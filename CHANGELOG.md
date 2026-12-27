# Changelog

## 3.2.0-beta.5 · 2026-12-27

- On Windows, retry certificate verification errors with the system HTTPS client. Keep HTTPS, redirect checks, download limits and package hashes.

## 3.2.0-beta.4 · 2026-12-27

- Added a visible photo, video or combined filter to both move modes. Changing the selection invalidates the preview. The server checks the selected type before moving files.

## 3.2.0-beta.3 · 2026-12-27

- Windows one-click installation with package checks, file and database backups, restart and rollback on startup failure.
- Running media operations prevent installation. Startup checks never initiate an install. Download-only mode remains available.
- Earlier versions require a final manual installation. Linux continues to use Flatpak.

## 3.2.0-beta.2 · 2026-12-26

- Linux opens directly in the browser without a separate status dialog. Launch again to reopen the running session. Quit from the app toolbar.

## 3.2.0-beta.1 · 2026-12-24

- CachyOS / Linux x86_64 Flatpak with a local browser UI, folder picker and XDG storage.
- Windows x64 online starter and offline build option.
- Fixed GitHub repository, stable/beta filters, notes before manual verified download.

## 3.1.0-beta.2 · 2026-12-24

- Custom selection now defaults to File date. The full move keeps automatic capture-date priority. The two modes remember independent choices while the window is open.
- Replaced letter labels with source and destination folder labels in German and English.

## 3.1.0-beta.1 · 2026-12-24

- Renamed Familienalbum Cleaner to Fozzys Media Organizer and rebuilt the Windows launcher with a fox and lens icon.
- Added German and English controls, persistent language choice and refreshed contrast, spacing and keyboard focus.
- Added optional GitHub Releases download checks. No repository is preconfigured in the local build.
- Added Windows handle-based duplicate removal, final byte checks and safer quarantine purge. Removed the retired Live Photo action endpoint.
- Added regression tests, Windows packaging workflow, issue forms and illustrated guides.

Known beta limits include unsigned binaries, German diagnostics and the need for real Windows and NAS acceptance tests. See [release checklist](docs/Release.md).

## 3.0

Linked source and existing destination files in the preview. Added verified single-row deletion.

## 2.9

Excluded identified Live Photos from search and sorting.
