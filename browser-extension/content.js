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
    sendResponse({ content: extractSelection(), title: document.title, url: location.href });
  }

function extractSelection() {
  const sel = window.getSelection();
  if (!sel || sel.rangeCount === 0) return '';
  const range = sel.getRangeAt(0);
  const text = sel.toString().trim();
  if (!text) return '';

  // ponytail: try to find nearest heading ancestor for section context
  let container = range.commonAncestorContainer;
  if (container.nodeType === Node.TEXT_NODE) container = container.parentElement;

  let heading = '';
  let el = container;
  while (el && el !== document.body) {
    const prev = el.previousElementSibling;
    if (prev && /^h[1-6]$/i.test(prev.tagName)) {
      heading = prev.textContent.trim();
      break;
    }
    // also check ancestors
    let sibling = el.parentElement;
    while (sibling) {
      const prevSib = sibling.previousElementSibling;
      if (prevSib && /^h[1-6]$/i.test(prevSib.tagName)) {
        heading = prevSib.textContent.trim();
        break;
      }
      sibling = sibling.parentElement;
    }
    if (heading) break;
    el = el.parentElement;
  }

  return heading ? `> **Section:** ${heading}\n\n${text}` : text;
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
