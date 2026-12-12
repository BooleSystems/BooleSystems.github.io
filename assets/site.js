// SPDX-License-Identifier: MIT
// The pages are rebuilt every hour, so this only covers the gap between a
// release and the next rebuild: if GitHub has a newer release than the one
// the page was built with, the version badge says so.
(function () {
  var badges = document.querySelectorAll('.version[data-repo]');
  if (!badges.length || !window.fetch) return;
  var repo = badges[0].getAttribute('data-repo');
  var built = badges[0].getAttribute('data-tag');
  var KEY = 'latest:' + repo, TTL = 10 * 60 * 1000;
  function apply(tag) {
    if (!/^v\d+\.\d+\.\d+[\w.-]*$/.test(tag) || tag === built) return;
    for (var i = 0; i < badges.length; i++) {
      if (badges[i].getAttribute('data-repo') !== repo) continue;
      var a = document.createElement('a');
      a.href = 'https://github.com/' + repo + '/releases/tag/' + tag;
      a.className = 'version new';
      a.textContent = tag + ' ↑';
      badges[i].parentNode.insertBefore(a, badges[i].nextSibling);
    }
  }
  try {
    var c = JSON.parse(sessionStorage.getItem(KEY));
    if (c && Date.now() - c.t < TTL) { apply(c.tag); return; }
  } catch (e) {}
  fetch('https://api.github.com/repos/' + repo + '/releases/latest', { headers: { Accept: 'application/vnd.github+json' } })
    .then(function (r) { if (!r.ok) throw 0; return r.json(); })
    .then(function (d) {
      try { sessionStorage.setItem(KEY, JSON.stringify({ tag: d.tag_name, t: Date.now() })); } catch (e) {}
      apply(d.tag_name);
    })
    .catch(function () {});
})();
