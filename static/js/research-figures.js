(() => {
  const dialog = document.querySelector('#research-figure-dialog');
  if (!dialog) return;
  const full = dialog.querySelector('#research-figure-full');
  const paper = dialog.querySelector('[data-figure-paper]');
  const credit = dialog.querySelector('[data-figure-credit]');
  let trigger;
  function setLink(link, url, title) {
    link.hidden = !url;
    link.textContent = url ? title : '';
    if (url) link.href = url;
    else link.removeAttribute('href');
  }
  document.querySelectorAll('[data-research-figure]').forEach(button => {
    button.addEventListener('click', () => {
      trigger = button;
      const d = button.dataset;
      full.src = d.fullSrc;
      full.alt = d.alt;
      dialog.querySelector('[data-original-image]').href = d.fullSrc;
      dialog.dataset.tone = d.tone;
      dialog.querySelector('#research-figure-title').textContent = d.title;
      dialog.querySelector('[data-figure-caption]').textContent = d.caption;
      dialog.querySelector('[data-figure-authors]').textContent = d.authors;
      dialog.querySelector('[data-figure-source]').textContent = d.paper ? '' : d.source;
      setLink(paper, d.paper, d.source);
      setLink(credit, d.creditUrl, d.creditLabel);
      const extra = button.nextElementSibling;
      const extraLinks = dialog.querySelector('.figure-extra-sources');
      extraLinks.replaceChildren();
      if (extra?.matches('template[data-extra-credits]')) extraLinks.append(extra.content.cloneNode(true));
      dialog.showModal();
    });
  });
  dialog.querySelector('[data-close-figure]').addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => trigger?.focus({preventScroll:true}));
  dialog.addEventListener('click', e => {
    const r = dialog.getBoundingClientRect();
    if (e.target === dialog && (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)) dialog.close();
  });
})();
