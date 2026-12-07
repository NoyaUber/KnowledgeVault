// Background service worker
importScripts("queue.js");

let savedCount = 0;
let flushing = false;

const DEFAULT_API_URL = 'https://knowledgevault-production-2d0d5f23.up.railway.app';

// Context menu items
const CONTEXT_MENU_SAVE_PAGE = 'kv-save-page';
const CONTEXT_MENU_SAVE_SELECTION = 'kv-save-selection';

// Create context menus + sync alarm on install
chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: CONTEXT_MENU_SAVE_PAGE,
    title: 'Save to KnowledgeVault',
    contexts: ['page']
  });

  chrome.contextMenus.create({
    id: CONTEXT_MENU_SAVE_SELECTION,
    title: 'Save selection to KnowledgeVault',
    contexts: ['selection']
  });

  chrome.alarms.create('kv-flush-queue', { periodInMinutes: 5 });
  flushQueue();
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

// Handle messages from popup, options and content scripts
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === 'incrementBadge') {
    savedCount++;
    updateBadge();
  } else if (request.action === 'saveContent') {
    getDefaults().then((defaults) => {
      submitCapture({
        title: request.payload.title,
        url: request.payload.url,
        content: request.payload.content,
        tags: request.payload.tags || defaults.tags,
        collection: request.payload.collection || defaults.collection
      }).then(sendResponse);
    });
    return true; // async response
  } else if (request.action === 'flushQueue') {
    flushQueue().then(() => updateBadge()).then(() => sendResponse({ ok: true }));
    return true;
  } else if (request.action === 'queueStatus') {
    queueCount().then((pending) => sendResponse({ pending }));
    return true;
  }
  return true;
});

// Sync queue when browser starts and login session ends (network regained)
chrome.runtime.onStartup.addListener(() => {
  savedCount = 0;
  chrome.alarms.create('kv-flush-queue', { periodInMinutes: 5 });
  flushQueue();
});

if (chrome.alarms && chrome.alarms.onAlarm) {
  chrome.alarms.onAlarm.addListener((alarm) => {
    if (alarm.name === 'kv-flush-queue') flushQueue();
  });
}

// Save functions
async function savePage(tabId) {
  try {
    const [result] = await chrome.tabs.sendMessage(tabId, { action: 'extract' });
    if (!result || !result.content) throw new Error('No content');

    const defaults = await getDefaults();
    const outcome = await submitCapture({
      title: result.title || 'Untitled',
      url: result.url || '',
      content: result.content,
      tags: defaults.tags,
      collection: defaults.collection
    });
    if (!outcome.ok) showNotification(`Error: ${outcome.error}`, true);
  } catch (err) {
    showNotification(`Error: ${err.message}`, true);
  }
}

async function saveSelection(tabId) {
  try {
    const [result] = await chrome.tabs.sendMessage(tabId, { action: 'extractSelection' });
    if (!result || !result.content) throw new Error('No selection');

    const defaults = await getDefaults();
    const outcome = await submitCapture({
      title: result.title || 'Selection',
      url: result.url || '',
      content: result.content,
      tags: defaults.tags,
      collection: defaults.collection
    });
    if (!outcome.ok) showNotification(`Error: ${outcome.error}`, true);
  } catch (err) {
    showNotification(`Error: ${err.message}`, true);
  }
}

// Upload now, or queue for later if the backend is unreachable.
async function submitCapture({ title, url, content, tags = [], collection = '' }) {
  const apiUrl = await getApiUrl();
  const maxChars = await getMaxChars();
  const item = {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    title: title || 'Untitled',
    url: url || '',
    content: (content || '').slice(0, maxChars),
    tags,
    collection: collection || ''
  };

  try {
    await uploadItem(apiUrl, item);
    savedCount++;
    // Opportunistic flush — backend is reachable again
    flushQueue();
    await updateBadge();
    showNotification('Saved to KnowledgeVault!');
    return { ok: true, queued: false };
  } catch (err) {
    if (isNetworkError(err)) {
      await enqueue(item);
      await updateBadge();
      showNotification('Backend unreachable — saved offline. Will sync automatically.');
      return { ok: true, queued: true };
    }
    return { ok: false, error: err.message };
  }
}

// Sync every queued item; stops on the first failure (still offline).
async function flushQueue() {
  if (flushing) return;
  flushing = true;
  try {
    const items = await listAll();
    if (!items.length) return;
    const apiUrl = await getApiUrl();

    let sent = 0;
    for (const item of items) {
      try {
        await uploadItem(apiUrl, item);
        await removeItem(item.id);
        sent++;
      } catch (err) {
        if (isNetworkError(err)) break; // still offline — retry next alarm
        // Permanent failure (bad payload etc.) — drop so it can't block queue
        await removeItem(item.id);
      }
    }

    if (sent > 0) {
      savedCount += sent;
      showNotification(`Synced ${sent} queued capture(s).`);
    }
  } catch (err) {
    console.error('Queue flush failed', err);
  } finally {
    flushing = false;
    updateBadge();
  }
}

async function updateBadge() {
  try {
    const pending = await queueCount();
    if (pending > 0) {
      chrome.action.setBadgeText({ text: String(pending) });
      chrome.action.setBadgeBackgroundColor({ color: '#f59e0b' }); // amber = pending
    } else {
      chrome.action.setBadgeText({ text: savedCount > 0 ? String(savedCount) : '' });
      chrome.action.setBadgeBackgroundColor({ color: '#16a34a' });
    }
  } catch (err) {
    console.error('Badge update failed', err);
  }
}

// fetch() rejects with TypeError on network failure (offline / DNS / refused).
// HTTP errors arrive as a normal response with ok=false → not queued.
function isNetworkError(err) {
  return err && err.name === 'TypeError' && /fetch|network/i.test(err.message || '');
}

async function getApiUrl() {
  return new Promise((resolve) => {
    chrome.storage.sync.get(['apiUrl'], (result) => {
      resolve(result.apiUrl || DEFAULT_API_URL);
    });
  });
}

async function getMaxChars() {
  return new Promise((resolve) => {
    chrome.storage.sync.get(['maxChars'], (result) => {
      resolve(result.maxChars || 50000);
    });
  });
}

// Default tags/collection configured in options
async function getDefaults() {
  return new Promise((resolve) => {
    chrome.storage.sync.get(['defaultTags', 'defaultCollection'], (result) => {
      resolve({
        tags: (result.defaultTags || '').split(',').map((t) => t.trim()).filter(Boolean),
        collection: result.defaultCollection || ''
      });
    });
  });
}

async function uploadItem(apiUrl, item) {
  const filename = `${item.title.replace(/[^a-z0-9]/gi, '_').substring(0, 50)}.md`;
  const markdown = `# ${item.title}\n\nSource: ${item.url}\n\n${item.content}`;

  const formData = new FormData();
  formData.append('file', new Blob([markdown], { type: 'text/markdown' }), filename);
  formData.append('title', item.title);
  if (item.tags && item.tags.length) formData.append('tags', item.tags.join(','));
  if (item.collection) formData.append('collection', item.collection);

  const response = await fetch(`${apiUrl}/api/documents/upload`, {
    method: 'POST',
    body: formData
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    const err = new Error(error.detail || `Upload failed: ${response.status}`);
    err.name = 'HttpError';
    throw err;
  }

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
