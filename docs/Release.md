# Release 3.2.0-beta.2

- Windows x64 · Run the tests and build.py per [INSTALL](INSTALL.md). The resulting dist ZIP is the full offline package. Run `python packaging/windows.py` to create the public online starter in public. Only the launcher, setup script, project files and notices ship in this starter.
- Linux x86_64 · Install flatpak, librsvg2-bin and ostree. Run `sh packaging/flatpak.sh` from the repository. CI installs GNOME 50 and runs packaging/smoke.py inside the resulting Flatpak to verify dependency loading.
- Review licensing, test the UI on both desktops, and test with disposable SMB data before production use. Verify quarantine, Live Photos, restore and interrupted transfers.
- The release job is limited to a main push with the exact versioned release commit message specified in the workflow. It requires both jobs, publishes a pre-release and includes SHA256SUMS.txt. Bump the workflow, notes, labels, docs and App/updates.py for each release. Never upload local data or the offline dependency bundle.
