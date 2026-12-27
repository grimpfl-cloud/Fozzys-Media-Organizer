# Fozzys Media Organizer · 3.2 Beta 4

[Windows and CachyOS installation](INSTALL.md#english)

## Set up

Extract the entire Windows x64 ZIP to a writable folder. Launch **Fozzys Media Organizer.exe**. Microsoft Edge WebView2 Runtime must be installed. Choose **EN** at the top. Some diagnostics and CSV exports remain in German.

![Home screen in German](home.png)

Start with copies in two test folders. Put a renamed duplicate in the destination folder, one unique file in the source folder and two different files with the same name in both folders. Close applications writing to these folders. To migrate later, close both versions, back up the old Daten folder and copy it to a fresh extraction. Older quarantine records refer to real files. Avoid managing the same quarantine from two separate databases.

## Scan and review

Use **Choose folder → Start scan**. Subfolders are included. Network shares use your Windows permissions. Enable similar-photo suggestions before scanning if desired. Skip cache forces a fresh comparison. Open Statistics after a job to review rates.

![Comparison using generated test pictures](compare.png)

Identical files are grouped by size and content digest. Use the bin to move a file to quarantine and the round arrow to restore it. Similar photos can be unique. Check them individually. Storage lets you sort files and folders by size and duplicate count. A central quarantine mirrors original paths and uses numbered folders for conflicts. Restore never overwrites an occupied path. Empty quarantine permanently removes verified entries across all recorded locations after confirmation.

## Reorganize an archive

![Year sorting and preview](preview.png)

In Quick selection and Custom selection, choose Photos only, Videos only or Photos & videos before previewing. Create a new preview after changing the selection.

Open **Sort by year → Custom selection**. Select the source and destination folders. Custom selection defaults to **File date**. The full move defaults to **Automatic**. Select Videos only for standalone videos. Enable destination comparison to find existing copies under different names. Underlined paths open the existing files for comparison.

- Move leaves existing copies in the source folder when matching is enabled.
- Merge moves missing items and removes verified extra copies from the source folder.
- Delete only removes copies already present in the destination folder.
- Delete source acts on that row immediately, regardless of its checkbox. It bypasses the Recycle Bin. Always verify your separate backup first.

In automatic mode the year comes from capture metadata when available. Inspect filename and filesystem fallbacks in the preview. Media bytes are preserved. Filesystem permissions, alternate streams and external album relationships are outside this guarantee. Detected Live Photos are hidden. Unrelated files with a shared base name may be excluded. Stripped, orphaned clips may be indistinguishable from normal videos.

## Optional updates



Select **Stable** or **Stable + Beta** and **Check now**. Startup checks never install anything. From Windows 3.2 Beta 3, **Update now** installs a compatible package and restarts the app. Finish media tasks first. Backups of affected program files, settings and the database are in `Daten/Updates/Backup-…/previous`. Quarantine stays in place. If startup fails, the updater attempts to restore the previous program files. Changed runtime dependencies require a fresh setup. **Download** only saves the package. Linux continues to use manual Flatpak installation.
