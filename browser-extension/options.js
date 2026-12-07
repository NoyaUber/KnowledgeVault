const DEFAULT_API_URL = 'https://knowledgevault-production-2d0d5f23.up.railway.app';
const DEFAULT_MAX_CHARS = 50000;

document.addEventListener('DOMContentLoaded', () => {
  const apiUrlInput = document.getElementById('api-url');
  const maxCharsInput = document.getElementById('max-chars');
  const saveBtn = document.getElementById('save');
  const statusEl = document.getElementById('status');

  // Load saved settings
  chrome.storage.sync.get(['apiUrl', 'maxChars'], (result) => {
    apiUrlInput.value = result.apiUrl || DEFAULT_API_URL;
    maxCharsInput.value = result.maxChars || DEFAULT_MAX_CHARS;
  });

  // Save settings
  saveBtn.addEventListener('click', () => {
    const apiUrl = apiUrlInput.value.trim() || DEFAULT_API_URL;
    const maxChars = parseInt(maxCharsInput.value) || DEFAULT_MAX_CHARS;

    chrome.storage.sync.set({ apiUrl, maxChars }, () => {
      statusEl.textContent = '✓ Settings saved';
      statusEl.style.color = '#16a34a';
      setTimeout(() => { statusEl.textContent = ''; }, 2500);
    });
  });
});
