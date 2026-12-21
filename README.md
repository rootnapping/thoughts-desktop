# 🌭 Thoughts

**A local-first notebook for Windows.** Capture an idea, turn it into a checklist, and find it later with full-text search or #tags. No account or cloud service required.

![Thoughts showing a checklist with one completed item in Classic Yellow](tasks-preview.png)

## Windows preview · v0.1.0-beta.1

Built for Windows x64. The interface is in English and supports multilingual notes. Choose Morning Mist, Oat Milk or Classic Yellow using the theme button in the sidebar.

If a Windows ZIP is available under Releases, extract the entire archive before running Thoughts.exe. Keep the accompanying _internal folder beside it. GitHub's Source code ZIP contains the project files. For a local build, follow the instructions below.

**Privacy** · App Lock hides the interface. The local database, backups and exported files are unencrypted. Back up important notes before testing a new build.

## Run

Keep the whole dist-light/Thoughts directory together. Launch Thoughts.exe. The app starts with a blank draft. Type in the body without a title to use the first line in the note list. Notes save automatically after a short pause. Select the folder under the title to move a note. Right-click a folder to rename or remove it. Use the dots menu for pin, trash and restore.

| Shortcut | Action |
| --- | --- |
| Ctrl+N | New note |
| Ctrl+K | Search |
| Ctrl+Shift+Space | Quick capture while Thoughts is running, if available |
| Ctrl+Enter | Save quick capture to Unfiled |
| Ctrl+B / I / U | Bold, italic, underline |
| F11 | Toggle focus mode |

Paste text or a screenshot. Select lines and press the checklist button to create tasks. Click the right-hand boxes to toggle completion. Return continues a list and a second Return on an empty item exits. Aa includes lists, highlighting and formatting. Double-click an image to change its width.

Use Ctrl+F for in-note search, Ctrl+Shift+V for plain text, Ctrl+Z and Ctrl+Y for undo and redo, and Ctrl+Shift+T to toggle the window above other windows. Add #tags inline and click # above the note list to browse. Font, size and spacing live under Settings > Editor appearance.

Version history is opt-in under Settings. When enabled, edits keep up to 30 compressed snapshots per note, usually one per minute of editing. Use the dots menu > Version history to preview and restore. Turning it off stops recording and retains saved versions. Restoring keeps a copy of the current text. Permanent deletion removes that note's local history. Database backups can still contain previous text.

 Export the current note as PDF, DOCX, Markdown or plain text. Text omits images. Markdown uses embedded image data. Word export preserves common inline formatting but may reflow.

## App Lock

Enable Settings > App Lock with your own password. Ctrl+L locks the window. Launching or minimizing the main window also locks it. Lock before stepping away. Quick capture requires unlocking. This is a local interface lock only. Files, backups, exports and older builds remain accessible to someone with the same Windows account. There is no in-app password recovery.

## Storage

Notes and embedded images live in %LOCALAPPDATA%\Thoughts\notes.sqlite. The database and backups are unencrypted. At startup the app saves at most one snapshot per day and keeps seven daily snapshots. Use Settings to back up to another drive, restore a trusted Thoughts backup or open the data folder. Restore replaces the library after saving a safety copy.

## Build on Windows

Use Python 3.13 and PowerShell in the project root.

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -X utf8 test_app.py
    .\.venv\Scripts\python.exe -X utf8 test_editor.py
    .\.venv\Scripts\pyinstaller.exe --distpath dist-light Light.spec

Tests use a temporary library. Close the app before rebuilding. The executable is unsigned. This is a beta build.


## Feedback

Please describe the steps, expected result, actual result, Windows version and app version. Use fictional notes when sharing screenshots. Do not attach your database, password file or personal backups.

## License

Thoughts is source-available. Personal use, internal work and private study are free. Selling the software or monetizing a modified version requires written permission. See [LICENSE](LICENSE) for the full terms.

## Third-party software

See [Third-party notices](THIRD_PARTY.md). The app icon is AI-generated. It is not an Apple emoji asset.
