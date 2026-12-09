/* dashboard.js - auto-refresh for the dashboard (US-04: "auto-refreshes to reflect new activity"). */
(function () {
  var box = document.getElementById('dash-live');
  if (!box) return;

  var INTERVAL_MS = 30000;
  var url = box.getAttribute('data-live-url');
  var stamp = document.getElementById('dash-updated');
  var meta = document.querySelector('meta[name="csrf-token"]');
  var csrf = meta ? meta.getAttribute('content') : '';
  var busy = false;
  var last = null;

  function clock() {
    return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  }

  function refresh() {
    if (busy || document.hidden) return Promise.resolve();
    busy = true;
    return fetch(url, { credentials: 'same-origin' })
      .then(function (r) {
        if (r.redirected || r.status === 401) { window.location.reload(); return null; }   // session ended
        if (!r.ok) throw new Error('refresh failed');
        return r.text();
      })
      .then(function (html) {
        if (html === null) return;
        if (html !== last) { box.innerHTML = html; last = html; }
        if (stamp) stamp.textContent = 'Updates automatically every 30 seconds. Last updated ' + clock() + '.';
      })
      .catch(function () { /* network problem: try again next time */ })
      .then(function () { busy = false; });
  }

  setInterval(refresh, INTERVAL_MS);
  document.addEventListener('visibilitychange', function () { if (!document.hidden) refresh(); });

  // "Mark all as read" button inside the notifications card
  box.addEventListener('click', function (e) {
    var btn = e.target.closest('[data-mark-read]');
    if (!btn) return;
    btn.disabled = true;
    fetch('/api/dashboard/notifications/read', {
      method: 'POST', credentials: 'same-origin', headers: { 'X-CSRF-Token': csrf }
    }).then(function () { last = null; return refresh(); });
  });
})();