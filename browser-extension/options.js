const DEFAULT_API_URL = 'https://knowledgevault-production-2d0d5f23.up.railway.app';
const DEFAULT_MAX_CHARS = 50000;

document.addEventListener('DOMContentLoaded', () => {
  const apiUrlInput = document.getElementById('api-url');
  const maxCharsInput = document.getElementById('max-chars');
  const tagsInput = document.getElementById('default-tags');
  const collectionInput = document.getElementById('default-collection');
  const saveBtn = document.getElementById('save');
  const statusEl = document.getElementById('status');
  const queueInfo = document.getElementById('queue-info');
  const syncBtn = document.getElementById('sync-now');
  const syncStatus = document.getElementById('sync-status');

  // Load saved settings
  chrome.storage.sync.get(
    ['apiUrl', 'maxChars', 'defaultTags', 'defaultCollection'],
    (result) => {
      apiUrlInput.value = result.apiUrl || DEFAULT_API_URL;
      maxCharsInput.value = result.maxChars || DEFAULT_MAX_CHARS;
      tagsInput.value = result.defaultTags || '';
      collectionInput.value = result.defaultCollection || '';
    }
  );

  // Save settings
  saveBtn.addEventListener('click', () => {
    const apiUrl = apiUrlInput.value.trim() || DEFAULT_API_URL;
    const maxChars = parseInt(maxCharsInput.value) || DEFAULT_MAX_CHARS;
    const defaultTags = tagsInput.value.trim();
    const defaultCollection = collectionInput.value.trim();

    chrome.storage.sync.set({ apiUrl, maxChars, defaultTags, defaultCollection }, () => {
      statusEl.textContent = '✓ Settings saved';
      statusEl.style.color = '#16a34a';
      setTimeout(() => { statusEl.textContent = ''; }, 2500);
    });
  });

  // Queue status
  function refreshQueue() {
    chrome.runtime.sendMessage({ action: 'queueStatus' }, (res) => {
      const pending = (res && res.pending) || 0;
      queueInfo.textContent = pending
        ? `${pending} capture(s) waiting to sync. They retry every 5 minutes.`
        : 'Queue is empty. All captures are saved.';
    });
  }
  refreshQueue();

  syncBtn.addEventListener('click', () => {
    syncBtn.disabled = true;
    syncStatus.textContent = 'Syncing...';
    syncStatus.style.color = '#666';
    chrome.runtime.sendMessage({ action: 'flushQueue' }, () => {
      refreshQueue();
      syncStatus.textContent = '✓ Sync attempted';
      syncStatus.style.color = '#16a34a';
      syncBtn.disabled = false;
    });
  });
});
