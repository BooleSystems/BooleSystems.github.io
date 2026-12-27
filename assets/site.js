// SPDX-License-Identifier: MIT
// The pages are rebuilt every hour, so this only covers the gap between a
// release and the next rebuild: if GitHub has a newer release than the one
// the page was built with, the version badge says so. Each project on the
// page is checked on its own.
(function () {
  var badges = document.querySelectorAll('.version[data-repo]');
  if (!badges.length || !window.fetch) return;
  var TTL = 10 * 60 * 1000, repos = {};
  for (var i = 0; i < badges.length; i++) {
    repos[badges[i].getAttribute('data-repo')] = badges[i].getAttribute('data-tag');
  }
  function apply(repo, built, tag) {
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
  Object.keys(repos).forEach(function (repo) {
    var built = repos[repo], KEY = 'latest:' + repo;
    try {
      var c = JSON.parse(sessionStorage.getItem(KEY));
      if (c && Date.now() - c.t < TTL) { apply(repo, built, c.tag); return; }
    } catch (e) {}
    fetch('https://api.github.com/repos/' + repo + '/releases/latest', { headers: { Accept: 'application/vnd.github+json' } })
      .then(function (r) { if (!r.ok) throw 0; return r.json(); })
      .then(function (d) {
        try { sessionStorage.setItem(KEY, JSON.stringify({ tag: d.tag_name, t: Date.now() })); } catch (e) {}
        apply(repo, built, d.tag_name);
      })
      .catch(function () {});
  });
})();

// Download buttons that open a menu (Linux: one entry per distro). Without
// JavaScript the menus are simply shown open (see the noscript style).
(function () {
  var buttons = document.querySelectorAll('.dl-open');
  for (var i = 0; i < buttons.length; i++) {
    buttons[i].addEventListener('click', function () {
      var menu = document.getElementById(this.getAttribute('aria-controls'));
      if (!menu) return;
      var open = this.getAttribute('aria-expanded') !== 'true';
      this.setAttribute('aria-expanded', open ? 'true' : 'false');
      menu.hidden = !open;
    });
  }
})();

// The language menu closes on a click outside it and on Esc.
(function () {
  var menu = document.querySelector('details.lang');
  if (!menu) return;
  document.addEventListener('click', function (e) {
    if (menu.open && !menu.contains(e.target)) menu.open = false;
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') menu.open = false;
  });
})();

// The section tabs shrink only when they do not fit on one line.
(function () {
  var tabs = document.querySelector('.subnav-tabs');
  if (!tabs) return;
  function fit() {
    tabs.classList.remove('tight', 'tighter');
    ['tight', 'tighter'].forEach(function (size) {
      if (tabs.scrollWidth > tabs.clientWidth) tabs.classList.add(size);
    });
  }
  fit();
  window.addEventListener('resize', fit);
  if (document.fonts) document.fonts.ready.then(fit);
})();
