# Safety review · 3.2 Beta

Use an independent verified backup. Stop other writers and sync clients while reorganizing files. Use a standard Windows account. Keep the executable, DLLs and Daten folder on a trusted local volume. Paths, cached metadata, CSV files and quarantine records are private.

## Review scope and fixes

- Reviewed direct deletion, preview actions, merging, transfers between volumes, quarantine restore and purge. Removed the unused pair deletion API.
- HTTP binds to loopback with a per-session token, Host and Origin checks. File actions use server-side rows and selection IDs. Do not expose this service through a proxy.
- Before deleting a duplicate the app checks file identities, compares the streams byte by byte and verifies a SHA-256 digest. The Windows path requests handles that deny sharing for writes and deletion. It marks the opened source for deletion by handle. Unsupported sharing or file disposition can cause a safe refusal. Closing a viewer may help.
- Cross-volume moves publish without replacement and compare again before removing the source. A failed operation may leave two copies. Review the report before retrying.
- Quarantine purge requires a matching preview and journal entry, then verifies contents against the recorded digest. It does not check for another copy in the archive. Purging a unique item is final.
- Optional update downloads use HTTPS and a fixed GitHub URL pattern, a bounded file size and GitHub asset digest. Only the explicit Windows Update now action installs and runs release code. The helper rechecks the digest after shutdown and limits extraction to program files. The digest does not protect against a compromised publisher. Keep backups private.

## Remaining risks

No independent audit or native Windows/SMB validation has been completed. Tests on Linux exercise the portable fallback, which cannot make a pathname deletion atomic against hostile concurrent replacements. Network disconnects, modified local databases, malicious media, compromised update accounts, directory races and external sync deletions remain risks. The app cannot reliably restore stripped Live Photo metadata. Do not treat any scan as a backup.

## Reporting

Stop the job if data loss is suspected. Preserve logs locally. Send a sanitized reproduction through GitHub private vulnerability reporting if enabled. Otherwise request a private contact without publishing sensitive details. Never upload real family media, NAS paths, usernames, database files or unredacted CSV reports.
