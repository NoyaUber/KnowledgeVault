const DEFAULT_API_URL = 'https://knowledgevault-production-2d0d5f23.up.railway.app';

document.addEventListener('DOMContentLoaded', () => {
  const pageInfo = document.getElementById('page-info');
  const saveBtn = document.getElementById('save-btn');
  const statusEl = document.getElementById('status');

  let currentTab = null;
  let apiUrl = DEFAULT_API_URL;

  // Load settings
  chrome.storage.sync.get(['apiUrl'], (result) => {
    apiUrl = result.apiUrl || DEFAULT_API_URL;
  });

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

      // Create markdown file and upload
      const title = result.title || currentTab.title || 'Untitled';
      const filename = `${title.replace(/[^a-z0-9]/gi, '_').substring(0, 50)}.md`;

      const markdown = `# ${title}\n\nSource: ${result.url || currentTab.url}\n\n${result.content}`;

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

      const data = await response.json();
      statusEl.textContent = `✓ Saved! ${data.chunks_created} chunks created`;
      statusEl.style.color = '#16a34a';

      // Update badge
      chrome.runtime.sendMessage({ action: 'incrementBadge' });

      setTimeout(() => window.close(), 1500);

    } catch (error) {
      statusEl.textContent = `✗ ${error.message}`;
      statusEl.style.color = '#dc2626';
      saveBtn.disabled = false;
      saveBtn.textContent = 'Save Page';
    }
  });
});
