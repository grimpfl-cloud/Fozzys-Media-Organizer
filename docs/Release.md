# Release checklist · v3.1.0-beta.2

1. Work from a clean checkout. Include the hidden .github directory. Do not commit the portable package, private archives, Daten or test logs. Review the MIT choice, SECURITY.md and THIRD_PARTY.md.
2. Run the Windows beta workflow. It runs tests, downloads pinned dependencies, builds the launcher and packages a ZIP with a SHA-256 file. The upload step runs only in private repositories. Public runs do not provide a downloadable ZIP. See [Windows installation](INSTALL.md) for local builds.
3. On clean Windows x64, test startup, language switching, folder picker, thumbnails, HEIC, MOV, RAW, both hyperlinks, one-click removal, quarantine and restore. Verify a new Live Photo is skipped and a genuine short video is included.
4. Repeat on a test SMB share. Include read-only files, a disconnected destination, denied permissions, locked files, long paths, conflicts, hard links and a transfer between volumes. Compare SHA-256 before and after each move. Record pass or fail without personal data.
5. Review the security and third-party checklists. Decide on signing and enable private security reports. The source archive may be evaluated separately from the binary distribution.
6. After approval, create a GitHub pre-release for the tag above. Paste the 3.1 changelog and known limits. The updater expects Fozzys-Media-Organizer-3.1.0-beta.2-Windows-x64.zip and a GitHub SHA-256 asset digest. It checks up to 30 releases with three-part versions and optional -beta.N suffixes. No release is published by this workflow.
7. For future releases bump CURRENT in App/updates.py and the visible version labels. Check the update path from the previous release, including a rejected wrong hash. A private GitHub repo does not support this anonymous updater.

Local verification covered cross-compilation, archive assembly, 25 automated filesystem and update tests, synthetic UI screenshots and a separate preview test with simulated Windows open calls. The [Beta 2 Windows build](https://github.com/grimpfl-cloud/Fozzys-Media-Organizer/actions/runs/51556345292) passed. Manual Windows and physical NAS acceptance tests remain open.
