// Content script: extract readable article content using a Readability-style scoring heuristic.
// ponytail: Readability.js (~100KB) can be vendorised later if extraction quality on complex sites becomes a real complaint.
// Current heuristic selects the block with highest text+paragraphs score among common article containers.
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === 'extract') {
    try {
      sendResponse({ content: extractContent(), title: document.title, url: location.href });
    } catch (error) {
      sendResponse({ error: error.message });
    }
  }
  if (request.action === 'extractSelection') {
    sendResponse({ content: String(window.getSelection()), title: document.title, url: location.href });
  }
  return true; // Keep channel open for async response
});

function extractContent() {
  const candidates = document.querySelectorAll(
    'article, main, [role="main"], .post, .article, .content, #content'
  );
  let best = null;
  let bestScore = 0;

  candidates.forEach((el) => {
    const text = el.innerText || '';
    const paragraphs = el.querySelectorAll('p').length;
    const score = text.length + paragraphs * 100;
    if (score > bestScore && text.length > 200) {
      bestScore = score;
      best = el;
    }
  });

  const root = best || document.body;
  const text = root.innerText || '';
  return text
    .split('\n')
    .map((l) => l.trim())
    .filter((l) => l.length > 0)
    .join('\n\n')
    .substring(0, 50000);
}
