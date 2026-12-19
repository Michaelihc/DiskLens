# DiskLens

Explore storage on your Windows C drive with an interactive treemap. Drill into folders, filter large or stale files, and review partial downloads. Select items to estimate savings toward a 1 TB goal. Selecting a parent replaces selections inside it.

## Run locally

Use Python 3.11 or newer on Windows. The app uses only the standard library.

~~~powershell
python server.py
~~~

Open [DiskLens](http://127.0.0.1:8765) and click **Rescan drive**. The first scan can take several minutes. Capacity updates every five seconds. The file index updates when you rescan. Stop the server with Ctrl+C.

## Privacy and estimates

- The server listens on loopback. Other local applications can access the index while it runs. Keep the project folder private and outside synced directories.
- Scans write file paths, sizes and modification times to `next.json` and `data.json` beside the scripts. Both files are ignored by Git. DiskLens never deletes scanned files. Your plan stays in the browser tab and clears on refresh or rescan.
- The map indexes folders and files from 50 MB, with selected partial downloads from 1 MB. The scanner skips reparse points and offline entries. Expand **Scan coverage and estimates** for access errors and skipped entries.
- Folder dates reflect the newest visible file. Categories are hints. Check for local edits and backups before removing anything yourself.
- Sizes use decimal units. Hard links are counted once for files of at least 1 MB. Removing one link may free no space if another remains.
