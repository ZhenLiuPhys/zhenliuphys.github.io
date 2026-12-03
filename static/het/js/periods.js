(function (root) {
  'use strict';
  function rangeFor(value, first = 1985, last = 2026) {
    if (value === 'undated') return {value, start:first, end:last, label:'Dates still to establish'};
    if (value === 'since-1990') return {value, start:1990, end:last, label:`1990–${last}`};
    if (value === 'before-1990' || value === '1980') return {value:'before-1990', start:first, end:1989, label:`${first}–1989`};
    if (/^\d{4}$/.test(value)) {
      const start = Number(value);
      if (start % 10 === 0 && start <= last && start + 9 >= first) return {value, start:Math.max(start, first), end:Math.min(start + 9, last), label:`${Math.max(start, first)}–${Math.min(start + 9, last)}`};
    }
    return {value:'', start:first, end:last, label:`${first}–${last}`};
  }
  const numeric = n => typeof n === 'number' && Number.isFinite(n);
  function episodeMatches(episode, period, role = '') {
    if (role && episode.role !== role) return false;
    if (!period.value) return true;
    const start = numeric(episode.start) ? episode.start : null;
    const end = numeric(episode.end) ? episode.end : null;
    if (period.value === 'undated') return !!(episode.endUnknown || episode.estimatedStart || episode.estimatedEnd || start === null || (end === null && !episode.ongoing));
    if (start === null && end === null) return false;
    const lo = start ?? end;
    // An undated former departure is never treated as an ongoing appointment.
    const hi = end ?? (episode.ongoing ? period.end : numeric(episode.latestYear) ? episode.latestYear : start);
    return lo <= period.end && hi >= period.start;
  }
  const api = Object.freeze({rangeFor, episodeMatches});
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.HETPeriods = api;
})(typeof globalThis === 'undefined' ? this : globalThis);
