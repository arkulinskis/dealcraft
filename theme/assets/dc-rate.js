/* The day-rate sum, in one place: #rate in the app (Pages/Rate) and the plain page /day-rate-calculator (server_code/RatePage.py)
   both use DCRate.calc, and tools/testing/test_desk.js checks it against examples worked out by hand. No tax rate is built in.

   before tax = take home / (1 - tax rate)
   needed     = before tax + costs
   paid days  = (52 x days a week - days off) x (days a week - unpaid days a week) / days a week
   day rate   = needed / paid days */
(function (root) {
  'use strict';
  var R = root.DCRate = {}, KEY = 'dealcraft.desk_rate';
  R.FIELDS = ['keep', 'tax', 'costs', 'week', 'off', 'unpaid', 'hours', 'cur'];
  R.EXAMPLE = { keep: '60000', tax: '25', costs: '10000', week: '5', off: '35', unpaid: '1', hours: '8', cur: '$' };

  /* a number from what someone typed ("60,000", "60k", "12.5"); null when it isn't one */
  R.num = function (text) {
    var s = String(text == null ? '' : text).slice(0, 40).toLowerCase().replace(/[^0-9.,k-]/g, ''), k = 1;
    if (/k$/.test(s)) { s = s.slice(0, -1); k = 1000; }
    if (!/\d/.test(s) || /[-k]/.test(s)) return null;
    var last = Math.max(s.lastIndexOf('.'), s.lastIndexOf(',')), whole = s, part = '';
    if (last >= 0) {
      var tail = s.slice(last + 1), both = s.indexOf('.') >= 0 && s.indexOf(',') >= 0;
      if (both || ((tail.length === 1 || tail.length === 2) && s.split(s[last]).length === 2)) { whole = s.slice(0, last); part = tail; }
    }
    var v = Number((whole.replace(/\D/g, '') || '0') + (part ? '.' + part.replace(/\D/g, '') : '')) * k;
    return isFinite(v) && v <= 1e9 ? v : null;
  };

  /* in: texts. out: {ok, errors: {field: text}, before, needed, paid, day, hour, ...} */
  R.calc = function (d) {
    var e = {}, n = {};
    ['keep', 'tax', 'costs', 'week', 'off', 'unpaid', 'hours'].forEach(function (k) { n[k] = String(d[k] == null ? '' : d[k]).trim() === '' ? null : R.num(d[k]); });
    if (!n.keep) e.keep = 'Type what you want to keep in a year.';
    if (n.tax === null) e.tax = 'Type your own rate. 0 is allowed.'; else if (n.tax > 90) e.tax = 'A rate from 0 to 90.';
    if (n.costs === null) { if (String(d.costs || '').trim()) e.costs = 'This is not an amount.'; else n.costs = 0; }
    if (!n.week || n.week > 7) e.week = 'From 1 to 7 days.';
    if (n.off === null) e.off = 'Type a number of days. 0 is allowed.'; else if (n.off > 300) e.off = 'At most 300 days.';
    if (n.unpaid === null) e.unpaid = 'Type a number of days. 0 is allowed.'; else if (n.week && n.unpaid >= n.week) e.unpaid = 'Fewer than the days you work.';
    if (!n.hours || n.hours > 24) e.hours = 'From 1 to 24 hours.';
    var out = { ok: false, errors: e };
    for (var k in e) return out;
    var before = n.keep / (1 - n.tax / 100), needed = before + n.costs, work = 52 * n.week - n.off, paid = work * (n.week - n.unpaid) / n.week;
    if (paid < 1) { e.off = 'No paid days are left.'; return out; }
    var day = needed / paid;
    return { ok: true, errors: {}, before: before, tax: before - n.keep, costs: n.costs, needed: needed, work: work, paid: paid, day: cent(day), hour: cent(day / n.hours),
      round: Math.ceil(cent(day) / 10 - 1e-9) * 10,
      /* the same income after a discount: how many more days you would have to work */
      more10: paid / 0.9 - paid, more20: paid / 0.8 - paid, unpaid: work - paid, cur: String(d.cur || '$').slice(0, 4) };
  };
  function cent(x) { return Math.round(x * 100 + 1e-7) / 100; }
  R.money = function (x, cur) {
    cur = cur || '$';
    var whole = Math.abs(x - Math.round(x)) < 0.005, s = Math.abs(x).toLocaleString('en-US', { minimumFractionDigits: whole ? 0 : 2, maximumFractionDigits: whole ? 0 : 2 });
    return (x < 0 ? '-' : '') + (/^[a-z]+$/i.test(cur) ? s + ' ' + cur : cur + s);
  };
  R.days = function (x) { return x.toLocaleString('en-US', { maximumFractionDigits: 1 }); };
  /* for the page in the app: texts in and out */
  R.calcJson = function (json) { return JSON.stringify(R.calc(JSON.parse(json))); };

  /* the plain page: a form with data-rate, outputs with data-out; numbers stay in this browser (the app reads the same key) */
  R.page = function (form) {
    function read() { var d = {}; R.FIELDS.forEach(function (k) { var i = form.elements[k]; d[k] = i ? i.value : ''; }); return d; }
    function show() {
      var d = read(), r = R.calc(d);
      R.FIELDS.forEach(function (k) {
        var i = form.elements[k], m = document.getElementById('e-' + k); if (!i) return;
        if (m) m.textContent = r.errors[k] || '';
        if (r.errors[k]) i.setAttribute('aria-invalid', 'true'); else i.removeAttribute('aria-invalid');
      });
      var o = function (k, v) { document.querySelectorAll('[data-out=' + k + ']').forEach(function (x) { x.textContent = v; }); };
      o('day', r.ok ? R.money(r.day, r.cur) : '-'); o('hour', r.ok ? R.money(r.hour, r.cur) : '-'); o('paid', r.ok ? R.days(r.paid) : '-');
      o('sum', r.ok ? R.money(r.needed, r.cur) + ' needed, divided by ' + R.days(r.paid) + ' paid days.' : 'Fill in the marked fields.');
      o('more', r.ok ? 'With 20% off this rate you would work ' + R.days(r.more20) + ' more days for the same income.' : '');
    }
    try { var old = JSON.parse(JSON.parse(localStorage.getItem(KEY) || 'null') || 'null'); if (old) R.FIELDS.forEach(function (k) { if (form.elements[k] && old[k] != null) form.elements[k].value = old[k]; }); } catch (x) {}
    form.addEventListener('input', function () { show(); try { localStorage.setItem(KEY, JSON.stringify(JSON.stringify(read()))); } catch (x) {} });
    form.addEventListener('submit', function (ev) { ev.preventDefault(); show(); });
    show();
  };
})(typeof window !== 'undefined' ? window : globalThis);
