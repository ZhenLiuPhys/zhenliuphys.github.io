// Research at a glance: figures select a research area; one area is open at a time.
(() => {
  const root = document.querySelector('.research-explorer');
  if (!root) return;
  const areas = [...root.querySelectorAll('details.area')];
  const tiles = [...root.querySelectorAll('.explorer-tile')];
  const topics = [...root.querySelectorAll('.topic-list details')];
  const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');

  function sync() {
    const open = areas.find(a => a.open);
    const id = open ? open.dataset.area : '';
    if (id) root.dataset.active = id;
    else delete root.dataset.active;
    tiles.forEach(tile => {
      const on = tile.dataset.area === id;
      tile.classList.toggle('is-active', on);
      tile.querySelector('.tile-select')?.setAttribute('aria-pressed', String(on));
    });
  }

  // Show only one topic: the given one, or none.
  function focusTopic(target) {
    topics.forEach(t => { t.open = t === target; });
  }

  areas.forEach(area => area.addEventListener('toggle', () => {
    if (area.open) {
      // Fallback for browsers without exclusive <details name>.
      areas.forEach(other => { if (other !== area && other.open) other.open = false; });
      // Topics left open in other areas would reappear next time; reset them.
      topics.forEach(t => { if (!area.contains(t)) t.open = false; });
    }
    sync();
  }));

  root.querySelectorAll('.tile-select').forEach(button => {
    button.addEventListener('click', () => {
      const area = root.querySelector(`details.area[data-area="${button.dataset.area}"]`);
      if (!area) return;
      const topic = button.dataset.topic ? document.getElementById(button.dataset.topic) : null;
      area.open = true;
      focusTopic(topic);
      sync();
      const target = topic || area;
      const box = target.getBoundingClientRect();
      const headerH = document.querySelector('.site-header')?.getBoundingClientRect().height || 68;
      if (box.top < headerH || box.top > innerHeight - 120) {
        target.scrollIntoView({ block: 'center', behavior: reduceMotion.matches ? 'auto' : 'smooth' });
      }
    });
  });

  sync();
})();
