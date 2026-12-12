document.documentElement.classList.add('js-ready');
const legacy = document.querySelector('#legacy-link');
if (legacy) {
  const destination = new URL(legacy.href);
  destination.search = location.search;
  if (location.hash) destination.hash = location.hash;
  legacy.href = destination.href;
  location.replace(destination.href);
} else {
  const people = document.querySelector('#people');
  const rows = [...document.querySelectorAll('.directory-row')];
  const form = document.querySelector('#directory-filters');
  const search = document.querySelector('#name-search');
  const role = document.querySelector('#role-filter');
  const periodButtons = [...document.querySelectorAll('button[data-period]')];
  const historyData = JSON.parse(document.querySelector('#history-data').textContent);
  let period = '';
  const selectedPeriod = () => HETPeriods.rangeFor(period, historyData.firstYear, historyData.lastYear);
  const normalize = value => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[’']/g, '').replace(/ø/g,'o').replace(/ł/g,'l');
  function episodesFor(row) {
    try {
      const episodes = JSON.parse(row.dataset.episodes || '[]');
      if (Array.isArray(episodes) && episodes.length) return episodes;
    } catch (_) {}
    return [{role:row.dataset.role, start:row.dataset.start ? Number(row.dataset.start):null, end:row.dataset.end ? Number(row.dataset.end):null, ongoing:row.dataset.current==='true'}];
  }
  function writeDirectoryURL(push = false) {
    const next = new URL(location.href);
    next.searchParams.delete('view');
    for (const [key,value] of [['q',search.value],['role',role.value],['decade',period]]) {
      if (value) next.searchParams.set(key,value); else next.searchParams.delete(key);
    }
    if (next.href !== location.href) history[push ? 'pushState' : 'replaceState'](null, '', next);
  }
  function applyFilters(update = true, push = false) {
    const query = normalize(search.value.trim());
    let visible = 0;
    for (const row of rows) {
      const periodMatches = episodesFor(row).some(episode => HETPeriods.episodeMatches(episode, selectedPeriod(), role.value));
      row.hidden = !(normalize(row.dataset.name).includes(query) && periodMatches);
      if (!row.hidden) visible++;
    }
    const total = rows.length;
    document.querySelector('#result-count').textContent = `${visible} ${visible === 1 ? 'person' : 'people'}${visible === total ? '' : ` of ${total}`} in the roster`;
    document.querySelector('#no-results').hidden = visible !== 0;
    const selected = selectedPeriod();
    for (const button of periodButtons) button.setAttribute('aria-pressed', String(button.dataset.period === selected.value));
    const context = selected.value === 'undated' ? 'Entries with incomplete or estimated dates.' : selected.value ? `People connected to ${selected.label}. Overlap includes documented service and labeled estimated dates.` : 'The complete roster includes members from before 1985 and entries with unknown dates.';
    document.querySelector('#roster-period-note').textContent = context;
    document.querySelector('#history-selection-note').textContent = selected.value === 'undated' ? 'Help establish the dates for the records below.' : selected.value ? `Exploring ${selected.label}. The roster below follows this selection.` : 'The chart covers 1985 onward. The complete roster below includes earlier members.';
    const invitation = document.querySelector('#contribution-copy');
    invitation.textContent = selected.value && selected.value !== 'undated' ? `Were you here during ${selected.label}? Missing names, memories, and photographs from those years are welcome.` : 'Missing a name or remembering a detail? Corrections, memories, and photographs from your time at Minnesota are welcome.';
    document.querySelector('#contribution-link').href = 'mailto:zliuphys@umn.edu?subject=' + encodeURIComponent('Minnesota HET people archive' + (selected.value && selected.value !== 'undated' ? ': ' + selected.label : ''));
    document.dispatchEvent(new CustomEvent('het:period-change', {detail:{period:selected.value,role:role.value}}));
    if (update) writeDirectoryURL(push);
  }
  function readDirectoryURL() {
    const url = new URL(location.href);
    search.value = url.searchParams.get('q') || '';
    const requestedRole = url.searchParams.get('role') || '';
    role.value = ['', 'Faculty', 'Postdoc', 'Student', 'Visitor', 'Graduate researcher', 'Undergraduate researcher', 'Master’s student'].includes(requestedRole) ? requestedRole : '';
    period = HETPeriods.rangeFor(url.searchParams.get('decade') || '', historyData.firstYear, historyData.lastYear).value;
    applyFilters(false);
    if (url.searchParams.has('view') || (url.searchParams.get('decade') || '') !== period) {
      url.searchParams.delete('view');
      if (period) url.searchParams.set('decade', period); else url.searchParams.delete('decade');
      history.replaceState(null, '', url);
    }
  }
  const expandButtons = [...document.querySelectorAll('.expand-button[data-expand]')];
  let expandMode = null; // null | 'current' | 'all'
  let suppressToggleSync = false;
  function paintExpandButtons() {
    for (const button of expandButtons) {
      const mode = button.dataset.expand;
      const active = expandMode === mode;
      button.setAttribute('aria-pressed', active ? 'true' : 'false');
      button.textContent = active
        ? (button.dataset.labelCollapse || 'Collapse')
        : (button.dataset.labelExpand || 'Expand');
    }
  }
  function inferExpandMode() {
    const visible = rows.filter(row => !row.hidden);
    if (!visible.length) return null;
    if (visible.every(row => row.open)) return 'all';
    const current = visible.filter(row => row.dataset.current === 'true');
    const alumni = visible.filter(row => row.dataset.current !== 'true');
    if (current.length && current.every(row => row.open) && alumni.every(row => !row.open)) return 'current';
    return null;
  }
  function setDirectoryOpen(mode) {
    suppressToggleSync = true;
    for (const row of rows) {
      if (row.hidden) {
        row.open = false;
        continue;
      }
      if (mode === 'all') row.open = true;
      else if (mode === 'current') row.open = row.dataset.current === 'true';
      else row.open = false;
    }
    // Keep suppression until after any deferred details "toggle" events.
    setTimeout(() => { suppressToggleSync = false; }, 0);
  }
  function applyExpandMode(mode) {
    if (expandMode === mode) {
      expandMode = null;
      setDirectoryOpen(null);
    } else {
      expandMode = mode;
      setDirectoryOpen(mode);
    }
    paintExpandButtons();
  }
  function syncExpandModeFromRows() {
    if (suppressToggleSync) return;
    expandMode = inferExpandMode();
    paintExpandButtons();
  }
  for (const button of expandButtons) {
    button.addEventListener('click', event => {
      event.preventDefault();
      event.stopPropagation();
      applyExpandMode(button.dataset.expand);
    });
  }
  for (const row of rows) {
    row.addEventListener('toggle', syncExpandModeFromRows);
  }
  for (const button of periodButtons) button.addEventListener('click', () => {
    period = button.dataset.period;
    applyFilters(true, true);
    if (expandMode) setDirectoryOpen(expandMode);
    paintExpandButtons();
  });
  if (people && form) {
    form.addEventListener('submit',event=>{ event.preventDefault(); applyFilters(); });
    form.addEventListener('input',()=>{ applyFilters(); if (expandMode) setDirectoryOpen(expandMode); paintExpandButtons(); });
    form.addEventListener('change',()=>{ applyFilters(); if (expandMode) setDirectoryOpen(expandMode); paintExpandButtons(); });
    form.addEventListener('reset',()=>setTimeout(()=>{ period = ''; applyFilters(); if (expandMode) setDirectoryOpen(expandMode); paintExpandButtons(); },0));
    readDirectoryURL();
  }
  paintExpandButtons();
  function revealHash(scroll = true) {
    let id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch (_) { return; }
    if (['research','photographs'].includes(id)) {
      id = 'people';
      const next = new URL(location.href); next.hash = id;
      history.replaceState(null, '', next);
    }
    const target = document.getElementById(id);
    if (!target) return;
    if (target.matches('.directory-row') && target.hidden) {
      search.value = ''; role.value = ''; period = '';
      applyFilters();
    }
    let ancestor = target;
    while (ancestor) {
      if (ancestor.tagName === 'DETAILS') ancestor.open = true;
      ancestor = ancestor.parentElement;
    }
    if (scroll) requestAnimationFrame(()=>target.scrollIntoView({block:'start'}));
  }
  document.addEventListener('click',event=>{
    const link = event.target.closest('a[href]');
    if (!link || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const destination = new URL(link.href);
    if (destination.origin !== location.origin || destination.pathname !== location.pathname || !destination.hash) return;
    let target;
    try { target = document.getElementById(decodeURIComponent(destination.hash.slice(1))); } catch (_) { return; }
    if (!target) return;
    event.preventDefault();
    history.pushState(null, '', destination);
    readDirectoryURL();
    revealHash();
    const focusTarget = target.matches('details') ? target.querySelector('summary') : target;
    focusTarget.focus({preventScroll:true});
  });
  window.addEventListener('popstate',()=>{ readDirectoryURL(); if (expandMode) setDirectoryOpen(expandMode); paintExpandButtons(); revealHash(); });
  window.addEventListener('hashchange',()=>revealHash());
  revealHash();
}
