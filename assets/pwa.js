// Installing the app and saving stroke data for offline use.
(function () {
  if (!('serviceWorker' in navigator)) return;
  navigator.serviceWorker.register('/sw.js').catch(function () {});
  var box = document.getElementById('app-box');
  if (!box || !('caches' in window)) return;
  box.style.display = 'block';
  var inst = document.getElementById('app-install'), save = document.getElementById('app-save'), msg = document.getElementById('app-msg');
  var get = function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } };
  var set = function (k) { try { localStorage.setItem(k, '1'); } catch (e) {} };
  var standalone = matchMedia('(display-mode: standalone)').matches || navigator.standalone;
  var ios = /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);

  var prompt = null;
  window.addEventListener('beforeinstallprompt', function (e) { e.preventDefault(); prompt = e; inst.style.display = ''; });
  window.addEventListener('appinstalled', function () { inst.style.display = 'none'; msg.textContent = 'Installed. You will find it on your home screen.'; });
  if (ios && !standalone) inst.style.display = '';
  inst.onclick = function () {
    if (prompt) { prompt.prompt(); prompt = null; inst.style.display = 'none'; }
    else msg.textContent = 'On iPhone or iPad: open the Share menu and choose “Add to Home Screen”.';
  };

  var steps = [['basic', '⬇ Save for offline: basic words + myths (about 3 MB)'], ['rest', '⬇ Save all other characters too (about 4 MB)']];
  function next() { return steps.find(function (s) { return !get('tcw-off-' + s[0]); }); }
  function label() {
    var n = next();
    save.style.display = n ? '' : 'none';
    if (n) save.textContent = n[1];
    if (get('tcw-off-basic')) msg.textContent = n ? '✓ Basic words and myths work offline.' : '✓ Every character works offline.';
  }
  async function run() {
    var n = next(); if (!n) return;
    save.disabled = true;
    try {
      msg.textContent = 'Downloading…';
      var r = await fetch('/offline/strokes-' + n[0] + '.json'); if (!r.ok) throw 0;
      var d = await r.json(), ks = Object.keys(d), c = await caches.open('strokes');
      for (var i = 0; i < ks.length; i += 50) {
        await Promise.all(ks.slice(i, i + 50).map(function (k) {
          return c.put('https://cdn.jsdelivr.net/npm/hanzi-writer-data@2.0.1/' + k + '.json', new Response(JSON.stringify(d[k]), { headers: { 'Content-Type': 'application/json' } }));
        }));
        msg.textContent = 'Saving characters ' + Math.min(i + 50, ks.length) + ' / ' + ks.length;
      }
      if (n[0] === 'basic') {
        msg.textContent = 'Saving myths and word lists…';
        var list = await (await fetch('/offline/pages.json')).json();
        await (await caches.open('saved')).addAll(list);
      }
      if (navigator.storage && navigator.storage.persist) navigator.storage.persist();
      set('tcw-off-' + n[0]); label();
    } catch (e) { msg.textContent = 'Could not save everything. Check the connection and try again.'; }
    save.disabled = false;
  }
  save.onclick = run;
  // the browser may have cleared the saved data in the meantime
  caches.has('strokes').then(function (ok) {
    if (!ok) try { steps.forEach(function (s) { localStorage.removeItem('tcw-off-' + s[0]); }); } catch (e) {}
    label();
  });
})();
