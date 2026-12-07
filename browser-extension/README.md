# KnowledgeVault Browser Extension

Save web pages directly to your KnowledgeVault knowledge base.

## Features

- 🚀 **One-click save** - Click extension icon to save current page
- 📄 **Smart extraction** - Scores candidate blocks (article/main/content) for best quality
- 🖱️ **Context menu** - Right-click → "Save to KnowledgeVault" or save selected text
- 🔔 **Notifications** - Desktop notification on success/failure
- 🔗 **Preserves metadata** - Saves title and source URL
- 📊 **Badge counter** - Shows number of pages saved this session
- ⚙️ **Custom backend** - Configure your own API URL in Options
- ⚡ **Direct upload** - Sends to your KnowledgeVault backend as Markdown

## Installation

### Chrome / Edge / Brave

1. Open `chrome://extensions/` (or `edge://extensions/`)
2. Enable **Developer mode** (toggle in top-right)
3. Click **Load unpacked**
4. Select the `browser-extension/` folder
5. Extension installed! Look for 🧠 icon in toolbar

### Firefox

1. Open `about:debugging#/runtime/this-firefox`
2. Click **Load Temporary Add-on**
3. Select `manifest.json` from `browser-extension/` folder
4. Extension loaded (temporary — resets on browser restart)

## Usage

**Method 1: Extension icon**
1. Navigate to any article/page
2. Click the 🧠 icon in toolbar
3. Click "Save Page"
4. ✓ Done!

**Method 2: Context menu**
1. Right-click anywhere on page → **"Save to KnowledgeVault"**
2. Or select text → right-click → **"Save selection to KnowledgeVault"**

Badge shows count of pages saved this session.

## Configuration

**Default backend:** `https://knowledgevault-production-2d0d5f23.up.railway.app`

**To use your own backend:**
1. Click extension icon → three-dot menu → **Options**
2. Enter your API URL (e.g., `http://localhost:8000` or your Railway/Vercel URL)
3. Set max characters limit
4. Click **Save Settings**

## Files

```
browser-extension/
├── manifest.json       # Extension config (Manifest V3)
├── popup.html          # Popup UI
├── popup.js            # Popup logic + API calls
├── options.html        # Settings page UI
├── options.js          # Settings persistence
├── background.js       # Service worker (badge, context menu, notifications)
├── content.js          # Content extraction with scoring heuristic
└── assets/
    └── icon-*.png      # Extension icons
```

## Limitations

- Content extraction uses a scoring heuristic (article/main/content blocks). Readability.js (~100KB) can be added if extraction quality on complex sites becomes a complaint.
- No offline queue yet (planned Phase 4)

## Roadmap

**Phase 1:** ✅ Foundation (manifest, popup, basic extraction)  
**Phase 2:** ✅ Context menu, options page, improved extraction, notifications  
**Phase 3:** ✅ Selection capture improvements, keyboard shortcuts  
**Phase 4:** ✅ Offline queue (IndexedDB), batch sync, tags/collections

## Development

After code changes:
1. Chrome: Go to `chrome://extensions/` → click **Reload** under extension
2. Firefox: Go to `about:debugging` → click **Reload**

## License

MIT — same as KnowledgeVault parent project
