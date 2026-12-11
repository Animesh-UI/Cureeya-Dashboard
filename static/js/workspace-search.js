document.addEventListener('DOMContentLoaded', () => {
  const dialog = document.getElementById('commandDialog');
  const openButton = document.getElementById('openCommandSearch');
  const input = document.getElementById('commandSearchInput');
  const results = document.getElementById('commandSearchResults');
  const resultItems = document.getElementById('commandSearchItems');
  if (!dialog || !openButton || !input || !results || !resultItems) return;
  const staticResults = dialog.querySelector('[data-static-results]');
  const dynamicResults = dialog.querySelector('[data-dynamic-results]');

  let debounceTimer;
  let activeRequest;
  const shortcutLabel = openButton.querySelector('kbd');
  if (shortcutLabel && /Mac|iPhone|iPad/.test(navigator.platform)) {
    shortcutLabel.textContent = '⌘ K';
  }

  function showQuickAccess() {
    staticResults.hidden = false;
    dynamicResults.hidden = true;
    resultItems.replaceChildren();
    input.removeAttribute('aria-activedescendant');
  }

  function showMessage(message) {
    const row = document.createElement('p');
    row.className = 'command-empty';
    row.textContent = message;
    resultItems.replaceChildren(row);
    dynamicResults.hidden = false;
    staticResults.hidden = true;
  }

  function addResult(result, index) {
    const link = document.createElement('a');
    link.className = 'command-item command-record';
    link.id = `workspace-result-${index}`;
    link.href = result.href;
    link.setAttribute('role', 'option');

    const kind = document.createElement('span');
    kind.className = 'command-record-kind';
    kind.textContent = result.kind === 'Manuscript' ? 'MS' : 'AU';

    const copy = document.createElement('span');
    copy.className = 'command-copy';
    const title = document.createElement('strong');
    title.textContent = result.title;
    const detail = document.createElement('small');
    detail.textContent = result.detail;
    copy.append(title, detail);

    const status = document.createElement('span');
    status.className = 'command-record-status';
    status.textContent = result.status;
    link.append(kind, copy, status);
    resultItems.append(link);
  }

  async function search(query) {
    if (activeRequest) activeRequest.abort();
    if (query.length < 2) {
      showQuickAccess();
      return;
    }

    activeRequest = new AbortController();
    try {
      const response = await fetch(
        `${dialog.dataset.searchUrl}?q=${encodeURIComponent(query)}`,
        { headers: { Accept: 'application/json' }, signal: activeRequest.signal }
      );
      if (!response.ok) throw new Error(`Search failed (${response.status})`);
      const data = await response.json();
      resultItems.replaceChildren();
      data.results.forEach(addResult);
      dynamicResults.hidden = false;
      staticResults.hidden = true;
      if (!data.results.length) showMessage('No matching authors or manuscripts.');
    } catch (error) {
      if (error.name === 'AbortError') return;
      showMessage('Search is unavailable. Please try again.');
    }
  }

  function openSearch() {
    if (!dialog.open) dialog.showModal();
    input.setAttribute('aria-expanded', 'true');
    input.value = '';
    showQuickAccess();
    window.clearTimeout(debounceTimer);
    window.setTimeout(() => input.focus(), 0);
  }

  openButton.addEventListener('click', openSearch);
  dialog.addEventListener('click', (event) => {
    if (event.target === dialog) dialog.close();
  });
  dialog.addEventListener('close', () => {
    input.setAttribute('aria-expanded', 'false');
    window.clearTimeout(debounceTimer);
    if (activeRequest) activeRequest.abort();
  });
  input.addEventListener('input', () => {
    window.clearTimeout(debounceTimer);
    if (activeRequest) activeRequest.abort();
    const query = input.value.trim();
    if (query.length < 2) {
      if (activeRequest) activeRequest.abort();
      showQuickAccess();
      return;
    }
    showMessage('Searching workspace…');
    debounceTimer = window.setTimeout(() => search(query), 180);
  });
  input.addEventListener('keydown', (event) => {
    const items = [...results.querySelectorAll('a[role="option"]')];
    if (event.key === 'ArrowDown' && items.length) {
      event.preventDefault();
      items[0].focus();
    } else if (event.key === 'Enter' && input.value.trim().length >= 2 && items.length) {
      event.preventDefault();
      items[0].click();
    }
  });
  results.addEventListener('keydown', (event) => {
    if (!['ArrowDown', 'ArrowUp'].includes(event.key)) return;
    const items = [...results.querySelectorAll('a[role="option"]')];
    const currentIndex = items.indexOf(document.activeElement);
    const nextIndex = event.key === 'ArrowDown'
      ? Math.min(currentIndex + 1, items.length - 1)
      : currentIndex <= 0 ? -1 : currentIndex - 1;
    event.preventDefault();
    (nextIndex < 0 ? input : items[nextIndex]).focus();
  });
  document.addEventListener('keydown', (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
      event.preventDefault();
      openSearch();
    }
  });
});
