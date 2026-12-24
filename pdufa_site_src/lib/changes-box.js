/* Latest additions box (build_changes_box.py). Two times are kept in this browser only (localStorage pb_lv): the
   latest view of a page with the box (cur) and the last such view of the visit before (prev); a new visit starts
   when 30 minutes have passed since cur. Lines added to pdufa.bio's records after prev get a "New" badge. The times
   are never sent; a click on a line is counted as the GA4 event changes_box_click (item kind, whether the line had
   the badge, ticker, page type). */
(function () {
  if (window.__chgb) return; window.__chgb = 1;
  var GAP = 30 * 60 * 1000, now = Date.now(), prev = 0;
  try {
    var s = JSON.parse(localStorage.getItem('pb_lv') || '{}');
    var cur = +s.cur || 0, before = +s.prev || 0;
    prev = (cur && now - cur > GAP) ? cur : before;
    localStorage.setItem('pb_lv', JSON.stringify({ prev: prev, cur: now }));
  } catch (e) { prev = 0; }
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function day(t) {
    var p = new Date(t).toLocaleDateString('en-US', { timeZone: 'America/New_York', month: 'numeric', day: 'numeric' }).split('/');
    return MON[+p[0] - 1] + ' ' + p[1];
  }
  var boxes = document.querySelectorAll('[data-chgbox]');
  for (var b = 0; b < boxes.length; b++) {
    var box = boxes[b], n = 0, lis = box.querySelectorAll('li[data-r]');
    if (prev) {
      for (var i = 0; i < lis.length; i++) {
        var r = Date.parse(lis[i].getAttribute('data-r'));
        if (r > prev) {
          lis[i].className += ' isnew'; n++;
          var sp = document.createElement('span'); sp.className = 'chn'; sp.textContent = 'New';
          lis[i].insertBefore(sp, lis[i].firstChild);
        }
      }
      var h = box.querySelector('[data-chg-h]');
      var atl = n === lis.length && box.getAttribute('data-more') ? 'At least ' : '';
      if (h) h.textContent = n ? (atl + n + (n === 1 ? ' addition' : ' additions') + ' since your last visit (' + day(prev) + ')')
        : 'Nothing added since your last visit (' + day(prev) + '). Latest additions:';
    }
  }
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('[data-chgbox] a[data-chg]') : null;
    if (!a || typeof gtag !== 'function') return;
    var li = a.closest('li');
    gtag('event', 'changes_box_click', {
      item_kind: a.getAttribute('data-chg') || '', is_new: li && /\bisnew\b/.test(li.className) ? 'yes' : 'no',
      ticker: a.getAttribute('data-t') || '', page_type: location.pathname.split('/')[1] || 'home'
    });
  }, true);
})();
