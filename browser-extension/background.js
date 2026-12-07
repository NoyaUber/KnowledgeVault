// Background service worker
let savedCount = 0;

const DEFAULT_API_URL = 'https://knowledgevault-production-2d0d5f23.up.railway.app';

// Context menu items
const CONTEXT_MENU_SAVE_PAGE = 'kv-save-page';
const CONTEXT_MENU_SAVE_SELECTION = 'kv-save-selection';

// Create context menus on install
chrome.runtime.onInstalled.addListener(() => {
  // Save entire page
  chrome.contextMenus.create({
    id: CONTEXT_MENU_SAVE_PAGE,
    title: 'Save to KnowledgeVault',
    contexts: ['page']
  });

  // Save selection
  chrome.contextMenus.create({
    id: CONTEXT_MENU_SAVE_SELECTION,
    title: 'Save selection to KnowledgeVault',
    contexts: ['selection']
  });
});

// Handle context menu clicks
chrome.contextMenus.onClicked.addListener((info, tab) => {
  if (info.menuItemId === CONTEXT_MENU_SAVE_PAGE) {
    savePage(tab.id);
  } else if (info.menuItemId === CONTEXT_MENU_SAVE_SELECTION) {
    saveSelection(tab.id);
  }
});

// Handle keyboard shortcuts
chrome.commands.onCommand.addListener((command) => {
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    if (!tabs || !tabs[0]) return;
    const tabId = tabs[0].id;
    if (command === 'save-page') {
      savePage(tabId);
    } else if (command === 'save-selection') {
      saveSelection(tabId);
    }
  });
});

// Handle messages from popup and content scripts
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === 'incrementBadge') {
    savedCount++;
    chrome.action.setBadgeText({ text: String(savedCount) });
    chrome.action.setBadgeBackgroundColor({ color: '#16a34a' });
  }
  return true;
});

// Reset badge on browser restart
chrome.runtime.onStartup.addListener(() => {
  savedCount = 0;
  chrome.action.setBadgeText({ text: '' });
});

// Save functions
async function savePage(tabId) {
  const apiUrl = await getApiUrl();

  try {
    const [result] = await chrome.tabs.sendMessage(tabId, { action: 'extract' });
    if (!result || !result.content) throw new Error('No content');

    await uploadContent(apiUrl, result.title || 'Untitled', result.url || '', result.content);
    showNotification('Page saved to KnowledgeVault!');
  } catch (err) {
    showNotification(`Error: ${err.message}`, true);
  }
}

async function saveSelection(tabId) {
  const apiUrl = await getApiUrl();

  try {
    const [result] = await chrome.tabs.sendMessage(tabId, { action: 'extractSelection' });
    if (!result || !result.content) throw new Error('No selection');

    await uploadContent(apiUrl, result.title || 'Selection', result.url || '', result.content);
    showNotification('Selection saved to KnowledgeVault!');
  } catch (err) {
    showNotification(`Error: ${err.message}`, true);
  }
}

async function getApiUrl() {
  return new Promise((resolve) => {
    chrome.storage.sync.get(['apiUrl'], (result) => {
      resolve(result.apiUrl || DEFAULT_API_URL);
    });
  });
}

async function uploadContent(apiUrl, title, url, content) {
  const filename = `${title.replace(/[^a-z0-9]/gi, '_').substring(0, 50)}.md`;
  const markdown = `# ${title}\n\nSource: ${url}\n\n${content}`;

  const formData = new FormData();
  formData.append('file', new Blob([markdown], { type: 'text/markdown' }), filename);
  formData.append('title', title);

  const response = await fetch(`${apiUrl}/api/documents/upload`, {
    method: 'POST',
    body: formData
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || `Upload failed: ${response.status}`);
  }

  savedCount++;
  chrome.action.setBadgeText({ text: String(savedCount) });
  chrome.action.setBadgeBackgroundColor({ color: '#16a34a' });

  return response.json();
}

function showNotification(message, isError = false) {
  chrome.notifications.create({
    type: 'basic',
    iconUrl: 'assets/icon-128.png',
    title: 'KnowledgeVault',
    message: message,
    priority: isError ? 2 : 0
  });
}