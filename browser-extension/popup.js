document.addEventListener('DOMContentLoaded', () => {
  const pageInfo = document.getElementById('page-info');
  const saveBtn = document.getElementById('save-btn');
  const syncBtn = document.getElementById('sync-now');
  const statusEl = document.getElementById('status');

  let currentTab = null;

  // Get active tab info
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    if (!tabs || tabs.length === 0) {
      pageInfo.textContent = 'No active tab found';
      saveBtn.disabled = true;
      return;
    }
    currentTab = tabs[0];
    pageInfo.textContent = `Title: ${currentTab.title}\n\nURL: ${currentTab.url}`;
  });

  // Show pending queue count
  chrome.runtime.sendMessage({ action: 'queueStatus' }, (res) => {
    if (res && res.pending > 0) {
      statusEl.textContent = `${res.pending} capture(s) waiting to sync`;
      statusEl.style.color = '#f59e0b';
    }
  });

  saveBtn.addEventListener('click', async () => {
    if (!currentTab) return;

    saveBtn.disabled = true;
    saveBtn.textContent = 'Saving...';
    statusEl.textContent = '';

    try {
      // Extract content from page using content script
      const [result] = await chrome.tabs.sendMessage(currentTab.id, {
        action: 'extract'
      });

      if (!result || !result.content) {
        throw new Error('Could not extract content from this page');
      }

      // Delegate upload + offline queueing to the service worker
      const outcome = await chrome.runtime.sendMessage({
        action: 'saveContent',
        payload: {
          title: result.title || currentTab.title || 'Untitled',
          url: result.url || currentTab.url,
          content: result.content
        }
      });

      if (!outcome || !outcome.ok) {
        throw new Error((outcome && outcome.error) || 'Save failed');
      }

      if (outcome.queued) {
        statusEl.textContent = '⏳ Backend unreachable — queued offline';
        statusEl.style.color = '#f59e0b';
      } else {
        statusEl.textContent = '✓ Saved to KnowledgeVault!';
        statusEl.style.color = '#16a34a';
        setTimeout(() => window.close(), 1200);
      }
    } catch (error) {
      statusEl.textContent = `✗ ${error.message}`;
      statusEl.style.color = '#dc2626';
    } finally {
      saveBtn.disabled = false;
      saveBtn.textContent = 'Save Page';
    }
  });

  syncBtn.addEventListener('click', () => {
    syncBtn.disabled = true;
    statusEl.textContent = 'Syncing...';
    chrome.runtime.sendMessage({ action: 'flushQueue' }, (res) => {
      chrome.runtime.sendMessage({ action: 'queueStatus' }, (status) => {
        if (status && status.pending > 0) {
          statusEl.textContent = `${status.pending} still queued — backend unreachable`;
          statusEl.style.color = '#f59e0b';
        } else {
          statusEl.textContent = '✓ Queue empty';
          statusEl.style.color = '#16a34a';
        }
        syncBtn.disabled = false;
      });
    });
  });
});
