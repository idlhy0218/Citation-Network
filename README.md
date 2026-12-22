<div align="center">
  <img src="assets/logo.png" width="160" alt="Citation Network Logo" />
  <h1>Citation Network Builder</h1>
  <p>
    <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
    <img src="https://img.shields.io/badge/version-1.2.2-186454?style=flat-square" alt="Version">
    <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey?style=flat-square" alt="Platform">
  </p>
  <p>
    <b>Analyze citation relationships in your Zotero library with OpenAlex, generate linked Obsidian notes,<br>and explore an interactive 2D citation graph with deep links back to desktop Zotero.</b>
  </p>
</div>

<p align="center">
  <img src="assets/demo.gif" width="800" alt="A Zotero collection becomes a citation graph and linked Obsidian notes" />
  <br>
  <a href="https://github.com/idlhy0218/Citation-Network/raw/refs/heads/main/promo/v2/Citation-Network-Builder-v2.mp4">Download the 30-second demo with sound (MP4, 1080p)</a>
</p>

**Windows x64** — [Download the portable app](https://github.com/idlhy0218/Citation-Network/releases/download/v1.2.2/Citation-Network-1.2.2-windows-x64.exe). Run it in a dedicated writable folder. Settings and cache stay next to the executable. The setup below is for running from source.

Hover cards adapt to font size and window width. During a drag, only the active node and its incident links move. Graphs with over 100 nodes or 300 links keep the drop position until you choose **Layout**.

---

## Quick Start (3 Steps)

### Step 1: Install Python & Dependencies
1. Download and install **Python 3.9+** from [python.org](https://python.org).
   > [!IMPORTANT]
   > On Windows, check the box **"Add python.exe to PATH"** at the bottom of the installer.
2. Open your terminal in the project folder and run:
   ```bash
   pip install -r requirements.txt
   ```

### Step 2: Configure `.env` (Only 3 Settings)
Duplicate `.env.example` and rename it to `.env`. Fill in these 3 lines:

```ini
ZOTERO_USER_ID=1234567                   # Your numeric ID from https://www.zotero.org/settings/keys
ZOTERO_API_KEY=your_private_key_here     # Create a key at https://www.zotero.org/settings/keys
OBSIDIAN_VAULT_PATH=C:\Users\Name\Vault  # Absolute path to your Obsidian Vault
```

### Step 3: Run the App
- **Windows**: Double-click **`run.bat`**
- **Or via Terminal**:
  ```bash
  python main.py
  ```

---

## Using the desktop app

![Citation graph with sample records](assets/workspace.png)

1. Choose a Zotero collection in **Library**. Use **Ctrl+F** to filter folders and **Esc** to clear the filter. Check the scope in the toolbar. **Entire library** selects all collections.
2. Enable **Create Obsidian notes** if needed and click **Build network**. Toggle **Activity** to show or hide the log.
3. In **Graph**, scroll to zoom, drag the background to pan and move individual nodes by dragging. Use **Style** to adjust layout and colors. Labels give priority to selected papers and search matches when space is tight.
4. Open **Citation index** and select a paper. **Cites** lists outgoing references and **Cited By** lists incoming citations. Click any record to navigate or choose **Open in Zotero** to inspect the source.

---

## Viewing in Obsidian

Notes are automatically organized inside your vault under a folder matching your Zotero collection name:

1. Open your vault in **Obsidian**.
2. Press `Ctrl + G` (or `Cmd + G` on Mac) to open **Graph View**.
3. In Graph View settings, set the filter to `path:"[Your Collection Name]"`.
4. Turn on **Arrows** under Display settings to see citation flow (`A ──> B` means paper A cites paper B).
5. Inside each note, click `[Open in Zotero]` to jump back to the desktop reference.

---

## Helpful Tips & FAQ

- **Don't use Obsidian?** No problem! Uncheck **`Create Obsidian notes`** in the GUI (or run `python main.py --cli --no-obsidian` in terminal) to use the app as a standalone 2D citation graph visualizer without writing any markdown files.
- **Do papers need DOIs?** Yes, OpenAlex matches citations via DOIs. Papers with DOIs in Zotero will automatically connect.
- **Can I re-run on the same folder?** Yes! Re-running safely updates citations. Any personal notes written below the auto-generated section in Obsidian are preserved.
- **Is my data safe?** Yes. Your `.env` API keys stay entirely on your local machine and are never shared.
- **Prefer the command line?** Run `python main.py --cli` for interactive terminal mode.

---

## License

MIT License. Free for academic and personal research use.
