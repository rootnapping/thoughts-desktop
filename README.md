<div align="center">

# 🌭 Thoughts

**Love Apple Notes, but use Windows?**

A quiet place for video ideas, half-finished thoughts and everyday checklists.  
Free to use · Works offline · No account or subscription

[![Download for Windows x64](download.svg)](https://github.com/rootnapping/thoughts-desktop/releases/download/v0.1.0-beta.1/Thoughts-v0.1.0-beta.1-windows-x64.zip)

**v0.1.0-beta.1** · ZIP · 32.6 MiB · [Release notes](https://github.com/rootnapping/thoughts-desktop/releases) · [Send feedback](https://github.com/rootnapping/thoughts-desktop/issues)

</div>

![Classic Yellow showing a creator's shot list, two completed shots and a caption draft](classic-yellow.png)

## Get started

1. Download the Windows ZIP above and choose **Extract All**.
2. Open the extracted **Thoughts** folder and double-click **Thoughts.exe**. Keep the `_internal` folder beside it.
3. Start typing. Thoughts saves automatically and uses the first line as the note title if you leave the title blank.

This beta is unsigned. Back up important notes before updating. The interface is in English and supports multilingual notes.

## For anyone with too many tabs open in their head

I built Thoughts because I missed how easy it was to open Apple Notes and get an idea down. On Windows, I wanted to do the same thing without stopping to pick a folder or name a document.

- **For creators** — Catch a hook while editing, paste a reference image, then select your shot list and click the checkbox icon. Completed shots stay in place, crossed out.
- **For overthinkers** — Put a thought in **Unfiled** before bed. Add `#later` and use the **#** button to find it tomorrow.
- **For everyday plans** — Pin a shopping list, check off items as you go and see your progress in the note list.

## Three light themes

Click the theme name at the bottom left to cycle through Morning Mist, Oat Milk and Classic Yellow. Classic Yellow is pictured above. Click either preview below to enlarge it.

| Morning Mist | Oat Milk |
|:---:|:---:|
| [![Morning Mist with a Saturday market checklist](morning-mist.png)](morning-mist.png) | [![Oat Milk with a journal entry about starting a second channel](oat-milk.png)](oat-milk.png) |

Choose your font, text size and line spacing in **Settings → Editor appearance**. Use **Aa** for headings, highlighting and lists. Double-click an image to resize it. Export a note as PDF, Word, Markdown or plain text.

## Quick capture

While Thoughts is running, press **Ctrl + Shift + Space** in another app. Write down the idea, then press **Ctrl + Enter** to save it to **Unfiled**. The shortcut needs to be available on your system.

<details>
<summary><strong>More keyboard shortcuts</strong></summary>

| Shortcut | Action |
|---|---|
| Ctrl + N | New note |
| Ctrl + K / Ctrl + F | Search all notes / find in this note |
| Ctrl + B / I / U | Bold / italic / underline |
| Ctrl + Shift + V | Paste plain text |
| Ctrl + Z / Y | Undo / redo |
| Ctrl + Shift + T | Keep the window on top |
| F11 | Focus mode |
| Ctrl + L | Lock Thoughts when App Lock is enabled |

</details>

## What stays on your PC

Notes and images live in `%LOCALAPPDATA%\Thoughts\notes.sqlite`. Thoughts has no built-in cloud sync.

**App Lock hides the interface. It does not encrypt your files.** Anyone with access to your Windows account may still read the database, backups and exports. Enable it in **Settings → App Lock**. Launching or minimizing the app locks it. There is no in-app password recovery.

<details>
<summary><strong>Backups and version history</strong></summary>

Thoughts keeps up to seven daily backups, created at startup. Use **Settings → Back up notes** to save a separate copy on another drive. Restoring a trusted backup replaces your library after saving a safety copy.

Version history is off by default. Enable it in Settings to keep up to 30 previous versions per note. Open **··· → Version history** to preview or restore a version. Turning history off stops new snapshots and keeps existing ones. Backups can retain earlier text even after you delete a note.

</details>

## Help shape Thoughts

What were you trying to do when you got stuck? What would make it a little easier? [Open an issue or join a conversation](https://github.com/rootnapping/thoughts-desktop/issues). I read every comment and use your feedback to decide what to improve next.

For bugs, please include your Windows version, the app version and steps to reproduce the problem. Use sample notes in screenshots. Keep your database, password file and backups private.

<details>
<summary><strong>Build from source on Windows</strong></summary>

Use Python 3.13 and PowerShell in the repository root. Close Thoughts before rebuilding. The tests use temporary libraries.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -X utf8 test_app.py
.\.venv\Scripts\python.exe -X utf8 test_editor.py
.\.venv\Scripts\pyinstaller.exe --distpath dist-light Light.spec
```

Keep the entire `dist-light/Thoughts` directory together.

</details>

## License

Thoughts is source-available. Personal use, internal work and private study are free. Commercializing the software or distributing modified versions requires written permission, subject to the exceptions in the [license](LICENSE). See [third-party notices](THIRD_PARTY.md) for dependency terms.

Thoughts is an independent project with no affiliation to Apple. The hot dog icon was AI-generated.

---

🌭 **Food for thought.**
