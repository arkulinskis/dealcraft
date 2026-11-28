/* px-kit.js: Dealcraft's drawing engines (the parts Python is too slow or clumsy for). window.PX:
     PX.today()                the browser's local date, YYYY-MM-DD (streaks and due dates follow the member's day)
     PX.fmtDate(iso, style)    'short' (6 Nov 2026), 'long' (6 November 2026), 'month', 'time'
     PX.weekday(day)           'M', 'T', ...
     PX.verifyUrl(code)        the public verification address of a credential
     PX.seal(size, label)      the verification stamp (SVG string): a hexagon with the Dealcraft funnel and brass seal
     PX.ring(pct, size, label) a progress ring (SVG string)
     PX.confetti()             a short burst of paper squares (skipped under reduced motion)
     PX.cert(c)                the 1000x707 certificate; c = {holder, credential, code, issued, status, demo, modules, track}
     PX.fitCert(wrap)          scale a certificate to its wrapper; returns a cleanup function
     PX.fig(name, opts)        a line diagram (SVG string) for a module or program (FIGS below). Colours come from CSS
                               variables, so it themes itself.
     PX.dealboard(el)          the landing hero: eight deals moving across a pipeline to Signed
     PX.radar(rows, opts)      the Deal Sense Check radar (SVG string): one spoke per program, weak spokes in brass
   Python reaches these through client_code/px.py and the Certificate / Seal / Ring / Hero / DealBoard components. */
(function () {
  'use strict';
  var PX = window.PX = window.PX || {};
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function reduced() { return !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches); }

  PX.today = function () {
    var d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  };
  PX.fmtDate = function (iso, style) {
    if (!iso) return '';
    var d = iso.length <= 10 ? new Date(iso + 'T12:00:00') : new Date(iso);
    if (isNaN(d.getTime())) return '';
    if (style === 'time') return d.toLocaleString(undefined, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
    var opts = style === 'long' ? { day: 'numeric', month: 'long', year: 'numeric' }
      : style === 'month' ? { month: 'long', year: 'numeric' } : { day: 'numeric', month: 'short', year: 'numeric' };
    return d.toLocaleDateString(undefined, opts);
  };
  PX.weekday = function (day) { return 'SMTWTFS'[new Date(day + 'T12:00:00').getDay()]; };
  PX.verifyUrl = function (code) { return location.origin + location.pathname + '#verify/' + encodeURIComponent(code); };

  /* ---------------------------------------------------------------- the stamp */
  PX.seal = function (size, label) {
    var s = size || 120, id = 'sl' + Math.random().toString(36).slice(2, 7);
    var hex = function (r) {
      var p = [];
      for (var i = 0; i < 6; i++) { var a = Math.PI / 6 + i * Math.PI / 3; p.push((50 + r * Math.cos(a)).toFixed(2) + ',' + (50 + r * Math.sin(a)).toFixed(2)); }
      return p.join(' ');
    };
    return '<svg class="px-seal" width="' + s + '" height="' + s + '" viewBox="0 0 100 100" role="img" aria-label="Dealcraft verification stamp">' +
      '<defs><path id="' + id + '" d="M50 50m-33 0a33 33 0 1 1 66 0a33 33 0 1 1-66 0"/></defs>' +
      '<polygon points="' + hex(48) + '" fill="var(--seal-bg, #0b6e6e)"/>' +
      '<polygon points="' + hex(43.5) + '" fill="none" stroke="var(--seal-ink, #fff)" stroke-width=".9" opacity=".75"/>' +
      '<text font-family="JetBrains Mono, ui-monospace, monospace" font-weight="700" font-size="6.4" letter-spacing="1.2" fill="var(--seal-ink, #fff)"><textPath href="#' + id + '" startOffset="0">' +
      esc(label || 'DEALCRAFT · VERIFIED · SIGNED ·') + '</textPath></text>' +
      '<g fill="var(--seal-ink, #fff)"><rect x="36" y="36" width="28" height="5.6" rx="2.8"/><rect x="40.2" y="45" width="19.6" height="5.6" rx="2.8"/>' +
      '<rect x="44.4" y="54" width="11.2" height="5.6" rx="2.8"/></g>' +
      '<circle cx="59" cy="62" r="4.2" fill="var(--seal-accent, #b8741a)" stroke="var(--seal-bg, #0b6e6e)" stroke-width="1.6"/></svg>';
  };

  PX.ring = function (pct, size, label) {
    var s = size || 64, r = s / 2 - 5, c = 2 * Math.PI * r, p = Math.max(0, Math.min(100, pct || 0));
    return '<span class="px-ring" style="width:' + s + 'px;height:' + s + 'px" role="img" aria-label="' + p + '% complete"><svg width="' + s + '" height="' + s + '" aria-hidden="true">' +
      '<circle cx="' + s / 2 + '" cy="' + s / 2 + '" r="' + r + '" fill="none" stroke="var(--c-surface-2)" stroke-width="5"/>' +
      '<circle cx="' + s / 2 + '" cy="' + s / 2 + '" r="' + r + '" fill="none" stroke="var(--c-brand)" stroke-width="5" stroke-linecap="round" stroke-dasharray="' + (c * p / 100).toFixed(1) + ' ' + c.toFixed(1) + '" transform="rotate(-90 ' + s / 2 + ' ' + s / 2 + ')"/></svg>' +
      '<b aria-hidden="true">' + esc(label != null && label !== '' ? label : p + '%') + '</b></span>';
  };

  PX.confetti = function () {
    if (reduced()) return;
    var box = document.createElement('div'); box.className = 'px-confetti'; box.setAttribute('aria-hidden', 'true');
    var cols = ['#0b6e6e', '#3fc1b5', '#0d2326', '#b8741a', '#e8a54b'];
    for (var i = 0; i < 64; i++) {
      var p = document.createElement('i');
      p.style.left = Math.random() * 100 + 'vw';
      p.style.background = cols[i % cols.length];
      p.style.animationDuration = (1.6 + Math.random() * 1.6) + 's';
      p.style.animationDelay = (Math.random() * .35) + 's';
      p.style.transform = 'rotate(' + Math.random() * 180 + 'deg)';
      box.appendChild(p);
    }
    document.body.appendChild(box);
    setTimeout(function () { box.remove(); }, 3800);
  };

  /* ---------------------------------------------------------------- diagrams */
  /* A diagram spec: nodes [id, x, y, w, label, kind] on a 400x225 grid, edges [from, to, dashed?].
     kind: '' (plain box), 'b' (brand: the good move), 'a' (accent: the risk, the gate, the signature), 'g' (ghost: context/data) */
  /* Generic diagrams. Every module and program has its own, written next to its content (FIGS in
     server_code/content_*.py) and built into window.BD_FIGS by tools/build_figs.py; those are merged in below. */
  var FIGS = {
    director: { cap: 'Find the right clients, earn the meeting, solve the problem, sign', n: [
      ['i', 10, 30, 110, 'right clients', 'g'], ['m', 145, 30, 110, 'first meeting', ''], ['p', 280, 30, 110, 'real problem', 'b'],
      ['v', 280, 140, 110, 'proposal', ''], ['n', 145, 140, 110, 'negotiation', ''], ['s', 10, 140, 110, 'signed', 'a']],
      e: [['i', 'm'], ['m', 'p'], ['p', 'v'], ['v', 'n'], ['n', 's'], ['s', 'i', 1]] },
    judgement: { cap: 'Smart move or red flag: the same move, judged by evidence', n: [
      ['c', 10, 100, 100, 'the move', 'g'], ['g', 150, 40, 110, 'smart move', 'b'], ['x', 150, 160, 110, 'red flag', 'a'],
      ['w', 290, 100, 100, 'the why', '']],
      e: [['c', 'g'], ['c', 'x'], ['g', 'w'], ['x', 'w']] },
    strategy: { cap: 'Grow where the evidence is: core, adjacent, new', n: [
      ['c', 10, 100, 100, 'core clients', 'b'], ['a', 150, 30, 110, 'adjacent', ''], ['n', 150, 100, 110, 'new market', ''],
      ['p', 150, 170, 110, 'partners', 'g'], ['o', 295, 100, 95, 'growth', 'a']],
      e: [['c', 'a'], ['c', 'n'], ['c', 'p'], ['a', 'o'], ['n', 'o'], ['p', 'o', 1]] },
    influence: { cap: 'Four rounds, one deal, one verdict', n: [
      ['s', 10, 30, 110, 'discovery', 'b'], ['t', 145, 30, 110, 'proposal', ''], ['r', 280, 30, 110, 'negotiation', 'a'],
      ['e', 280, 140, 110, 'the signer', ''], ['v', 145, 140, 110, 'verdict', 'b'], ['d', 10, 140, 110, 'debrief', 'g']],
      e: [['s', 't'], ['t', 'r'], ['r', 'e'], ['e', 'v'], ['v', 'd']] },
    metrics: { cap: 'Measure outcomes, not activity', n: [
      ['a', 10, 40, 110, 'emails sent', 'g'], ['b', 10, 150, 110, 'calls made', 'g'], ['e', 160, 40, 110, 'win rate', 'b'],
      ['f', 160, 150, 110, 'retention', 'b'], ['o', 300, 95, 90, 'revenue', 'a']],
      e: [['a', 'e', 1], ['b', 'f', 1], ['e', 'o'], ['f', 'o']] },
    casefile: { cap: 'What happened, the decision behind it, the lesson', n: [
      ['h', 10, 100, 100, 'what happened', 'a'], ['g', 150, 40, 110, 'the decision', ''], ['c', 150, 160, 110, 'the cost', 'g'],
      ['l', 290, 100, 100, 'the lesson', 'b']],
      e: [['h', 'g'], ['h', 'c'], ['g', 'l'], ['c', 'l', 1]] },
    library: { cap: 'Primary sources, checked, sorted by program', n: [
      ['b', 10, 40, 90, 'books', 'g'], ['p', 10, 110, 90, 'research', 'g'], ['t', 10, 180, 90, 'laws', 'g'],
      ['l', 160, 110, 90, 'library', 'b'], ['m', 300, 110, 90, 'modules', 'a']],
      e: [['b', 'l'], ['p', 'l'], ['t', 'l'], ['l', 'm']] },
    studio: { cap: 'A first email that earns a reply', n: [
      ['t', 10, 20, 110, 'why them, now', 'b'], ['s', 10, 100, 110, 'their problem', ''], ['o', 10, 180, 110, 'proof', ''],
      ['a', 150, 100, 100, 'one small ask', 'a'], ['i', 285, 60, 105, 'a reply', 'b'], ['f', 285, 140, 105, 'a meeting', 'g']],
      e: [['t', 'a'], ['s', 'a'], ['o', 'a'], ['a', 'i'], ['i', 'f']] },
    riskplan: { cap: 'A mutual plan: both sides own steps to a date', n: [
      ['r', 10, 100, 100, 'go-live date', 'a'], ['d', 150, 30, 110, 'prove problem', 'b'], ['l', 150, 100, 110, 'decide', ''],
      ['a', 150, 170, 110, 'sign', 'g'], ['s', 295, 100, 95, 'value', 'b']],
      e: [['r', 'd'], ['r', 'l'], ['r', 'a'], ['a', 's', 1], ['d', 's']] },
    funnel: { cap: 'Work backwards from the target to the activity', n: [
      ['t', 10, 30, 110, 'revenue target', 'a'], ['d', 145, 30, 110, 'deals needed', ''], ['o', 280, 30, 110, 'opportunities', ''],
      ['m', 280, 140, 110, 'meetings', ''], ['c', 145, 140, 110, 'conversion', 'b'], ['a', 10, 140, 110, 'outreach', 'g']],
      e: [['t', 'd'], ['d', 'o'], ['o', 'm'], ['m', 'a'], ['c', 'm', 1]] },
    tam: { cap: 'Two ways to size a market; trust the bottom-up one', n: [
      ['t', 10, 40, 110, 'top-down', 'g'], ['b', 10, 160, 110, 'bottom-up', 'b'], ['s', 160, 40, 90, 'TAM', ''],
      ['a', 160, 100, 90, 'SAM', ''], ['o', 160, 160, 90, 'SOM', 'a'], ['c', 290, 100, 100, 'sanity check', 'b']],
      e: [['t', 's'], ['s', 'a'], ['a', 'o'], ['b', 'o'], ['o', 'c'], ['t', 'c', 1]] },
    zopa: { cap: 'Your walk-away, theirs, and the zone between', n: [
      ['b', 10, 40, 110, 'your BATNA', 'g'], ['r', 10, 160, 110, 'their BATNA', 'g'], ['w', 150, 40, 110, 'walk-away', 'a'],
      ['x', 150, 160, 110, 'their limit', 'a'], ['z', 290, 100, 100, 'ZOPA', 'b']],
      e: [['b', 'w'], ['r', 'x'], ['w', 'z'], ['x', 'z']] },
    unit: { cap: 'What a customer costs to win, and what they are worth', n: [
      ['s', 10, 40, 110, 'sales spend', 'g'], ['n', 10, 160, 110, 'new customers', 'g'], ['c', 160, 40, 90, 'CAC', 'a'],
      ['l', 160, 160, 90, 'LTV', 'b'], ['r', 290, 100, 100, 'LTV : CAC', 'b']],
      e: [['s', 'c'], ['n', 'c'], ['n', 'l', 1], ['c', 'r'], ['l', 'r']] },
    forecast: { cap: 'Stale deals slip; champions close', n: [
      ['p', 10, 100, 100, 'pipeline', 'g'], ['c', 150, 30, 110, 'commit', 'b'], ['b', 150, 100, 110, 'best case', ''],
      ['o', 150, 170, 110, 'stale: out', 'a'], ['a', 295, 100, 95, 'the call', 'b']],
      e: [['p', 'c'], ['p', 'b'], ['p', 'o'], ['c', 'a'], ['b', 'a', 1]] },
  };
  if (window.BD_FIGS) { for (var fk in window.BD_FIGS) { if (Object.prototype.hasOwnProperty.call(window.BD_FIGS, fk)) FIGS[fk] = window.BD_FIGS[fk]; } }
  function renderFig(spec, opts) {
    opts = opts || {};
    var H = 26, byId = {}, out = '';
    spec.n.forEach(function (n) { byId[n[0]] = n; });
    var mid = function (n) { return [n[1] + n[3] / 2, n[2] + H / 2]; };
    var aid = 'ar' + Math.random().toString(36).slice(2, 7);
    out += '<defs><marker id="' + aid + '" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 8 4 0 8z" fill="var(--fig-line)"/></marker></defs>';
    spec.e.forEach(function (e) {
      var a = byId[e[0]], b = byId[e[1]];
      if (!a || !b) return;
      var p = mid(a), q = mid(b), x1, y1, x2, y2;
      if (Math.abs(q[0] - p[0]) > Math.abs(q[1] - p[1]) * 1.2) {
        x1 = p[0] < q[0] ? a[1] + a[3] : a[1]; y1 = p[1]; x2 = p[0] < q[0] ? b[1] : b[1] + b[3]; y2 = q[1];
      } else {
        x1 = p[0]; y1 = p[1] < q[1] ? a[2] + H : a[2]; x2 = q[0]; y2 = p[1] < q[1] ? b[2] : b[2] + H;
      }
      var cx = (x1 + x2) / 2;
      var d = Math.abs(y2 - y1) < 2 || Math.abs(x2 - x1) < 2 ? 'M' + x1 + ' ' + y1 + 'L' + x2 + ' ' + y2
        : (Math.abs(x2 - x1) > Math.abs(y2 - y1) ? 'M' + x1 + ' ' + y1 + 'C' + cx + ' ' + y1 + ' ' + cx + ' ' + y2 + ' ' + x2 + ' ' + y2
          : 'M' + x1 + ' ' + y1 + 'C' + x1 + ' ' + (y1 + y2) / 2 + ' ' + x2 + ' ' + (y1 + y2) / 2 + ' ' + x2 + ' ' + y2);
      out += '<path class="fe" d="' + d + '" fill="none" stroke="var(--fig-line)" stroke-width="1.3"' + (e[2] ? ' stroke-dasharray="4 3"' : '') + ' marker-end="url(#' + aid + ')"/>';
    });
    spec.n.forEach(function (n) {
      var k = n[5] || '';
      out += '<g class="fn' + (k ? ' k-' + k : '') + '"><rect x="' + n[1] + '" y="' + n[2] + '" width="' + n[3] + '" height="' + H + '" rx="5"/>' +
        '<text x="' + (n[1] + n[3] / 2) + '" y="' + (n[2] + 17) + '" text-anchor="middle">' + esc(n[4]) + '</text></g>';
    });
    var title = opts.title || spec.cap;
    return '<svg class="px-fig" viewBox="0 0 400 225" role="img" aria-label="' + esc(title) + '">' + out + '</svg>';
  }
  PX.fig = function (name, opts) { return renderFig(FIGS[name] || FIGS.director, opts); };
  PX.figCaption = function (name) { return (FIGS[name] || FIGS.director).cap; };

  /* ---------------------------------------------------------------- the landing hero: the live deal board */
  /* Eight fictional deals move stage by stage across a pipeline (Prospect, Meeting, Proposal, Signed). The ones that
     close get a brass "Signed" stamp and the quarter's total counts up. Each card links to the module that teaches
     the move that won it. Moves are FLIP transitions (transform only); reduced motion places every card at once. */
  var STAGES = ['Prospect', 'Meeting', 'Proposal', 'Signed'];
  var DEALS = [   // [company, value in $, last stage, the move, module]
    ['Alder Clinics', 36000, 3, 'Discovery found the real cost', 'sel-discovery'],
    ['Brightline Freight', 140000, 3, 'Multithreaded the buying group', 'sel-committee'],
    ['Corvo Hotels', 22000, 2, 'Mutual action plan agreed', 'sel-proposal'],
    ['Dunmore Steel', 410000, 3, 'Held price with a real BATNA', 'neg-prep'],
    ['Elm Street Bakery', 4000, 3, 'Warm intro from a client', 'pro-network'],
    ['Fjord Analytics', 95000, 1, 'Trigger-based first email', 'pro-outbound'],
    ['Granite Build', 1100000, 2, 'Through procurement', 'neg-procurement'],
    ['Halden Partners', 60000, 3, 'Reseller with fair margin', 'par-channel']];
  function kmoney(v) {
    if (!v) return '$0';
    return v >= 1000000 ? '$' + (v / 1000000).toFixed(2).replace(/0+$/, '').replace(/\.$/, '') + 'M' : '$' + Math.round(v / 1000) + 'k';
  }
  PX.kmoney = kmoney;
  PX.dealboard = function (el) {
    if (!el) return function () {};
    var lanes = STAGES.map(function (s, i) {
      return '<div class="dbd-lane" data-i="' + i + '"><div class="dbd-lh"><span>' + esc(s) + '</span><b class="dbd-n">0</b></div><div class="dbd-cards"></div></div>';
    }).join('');
    el.innerHTML =
      '<div class="dbd">' +
      '<div class="dbd-top" aria-live="polite"><span class="dbd-q">This quarter</span>' +
      '<span class="dbd-total"><b>$0</b> signed</span></div>' +
      '<div class="dbd-board">' + lanes + '</div>' +
      '<p class="dbd-cap">Fictional deals. Tap one to learn the move that won it.</p></div>';
    var laneEls = el.querySelectorAll('.dbd-cards'), counts = el.querySelectorAll('.dbd-n'),
      total = el.querySelector('.dbd-total b'), root = el.querySelector('.dbd');
    var cards = DEALS.map(function (d) {
      var a = document.createElement('a');
      a.className = 'dbd-card';
      a.href = '#module/' + d[4];
      a.setAttribute('aria-label', d[0] + ', ' + kmoney(d[1]) + ': ' + d[3] + '. Learn this move.');
      a.innerHTML = '<span class="co">' + esc(d[0]) + '</span><span class="v">' + kmoney(d[1]) + '</span>' +
        '<span class="mv">' + esc(d[3]) + '</span><span class="stamp" aria-hidden="true">Signed</span>';
      a._stage = 0;
      laneEls[0].appendChild(a);
      return a;
    });
    function recount() {
      var n = [0, 0, 0, 0], sum = 0;
      cards.forEach(function (c, i) { n[c._stage] += 1; if (c._stage === 3) sum += DEALS[i][1]; });
      for (var k = 0; k < 4; k++) counts[k].textContent = String(n[k]);
      total.textContent = kmoney(sum);
    }
    function move(i, animate) {
      var c = cards[i];
      if (c._stage >= DEALS[i][2]) return;
      var first = c.getBoundingClientRect();
      c._stage += 1;
      laneEls[c._stage].appendChild(c);
      if (c._stage === 3) c.classList.add('won');
      recount();
      if (!animate) return;
      var last = c.getBoundingClientRect();
      c.style.transition = 'none';
      c.style.transform = 'translate(' + (first.left - last.left) + 'px,' + (first.top - last.top) + 'px)';
      void c.offsetWidth;
      c.style.transition = '';
      c.style.transform = '';
    }
    var timers = [];
    recount();
    if (reduced()) {
      root.classList.add('calm');
      for (var s = 0; s < 3; s++) for (var j = 0; j < cards.length; j++) move(j, false);
    } else {
      var order = [4, 0, 5, 1, 7, 3, 2, 6], t = 500;
      for (var step = 0; step < 3; step++) {
        order.forEach(function (idx) {
          if (DEALS[idx][2] > step) { timers.push(setTimeout(function () { move(idx, true); }, t)); t += 170; }
        });
        t += 420;
      }
      timers.push(setTimeout(function () { root.classList.add('done'); }, t + 200));
    }
    return function () { timers.forEach(clearTimeout); };
  };

  /* ---------------------------------------------------------------- the certificate */
  PX.cert = function (c) {
    var arch = c.track === 'fellow';
    var issued = c.issued ? new Date(c.issued).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' }) : '';
    var mods = c.modules || [];
    var grid = '';
    for (var y = 40; y < 707; y += 40) grid += '<line x1="0" y1="' + y + '" x2="1000" y2="' + y + '"/>';
    return '<div class="px-cert' + (arch ? ' arch' : '') + '" data-cert>' +
      '<svg class="grid" viewBox="0 0 1000 707" aria-hidden="true"><g>' + grid + '</g></svg>' +
      '<div class="frame"></div>' +
      (c.demo ? '<div class="sample">SAMPLE RECORD</div>' : '') +
      '<div class="inner">' +
      '<div class="top"><div class="mark">' + PX.seal(64) + '</div><div><div class="inst">DEALCRAFT</div><div class="sub">' +
      (arch ? 'DEALMAKER CREDENTIAL' : 'PROGRAM CERTIFICATE') + ' · DEAL RECORD</div></div>' +
      '<div class="docno">DOC. ' + esc(c.code) + '</div></div>' +
      '<div class="certify">This certifies that</div>' +
      '<div class="holder">' + esc(c.holder) + '</div>' +
      '<div class="has">' + (arch ? 'holds the Business Development Foundations certificate and four specialist certificates, and is recognised as' :
        'completed every module, drill and challenge of the program and passed its final examination for the') + '</div>' +
      '<div class="cred">' + esc(c.credential) + '</div>' +
      (mods.length ? '<div class="mods">' + mods.map(function (m, i) { return '<span><b>' + String(i + 1).padStart(2, '0') + '</b> ' + esc(m) + '</span>'; }).join('') + '</div>' : '') +
      '<div class="bottom"><div class="cell"><span>ISSUED</span><b>' + esc(issued) + '</b></div>' +
      '<div class="cell"><span>CREDENTIAL ID</span><b>' + esc(c.code) + '</b></div>' +
      '<div class="cell"><span>VERIFY</span><b>Dealcraft register, #verify</b></div>' +
      '<div class="stampbox">' + PX.seal(110) + '</div></div>' +
      '</div>' + (c.status === 'revoked' ? '<div class="stamp">REVOKED</div>' : '') + '</div>';
  };
  PX.fitCert = function (wrap) {
    function fit() {
      var cert = wrap.querySelector('[data-cert]');
      if (!cert) return;
      var w = wrap.clientWidth || 1000, s = Math.min(1, w / 1000);
      cert.style.transform = 'scale(' + s + ')';
      wrap.style.height = Math.ceil(707 * s) + 'px';
    }
    fit();
    var ro = window.ResizeObserver ? new ResizeObserver(fit) : null;
    if (ro) ro.observe(wrap);
    window.addEventListener('resize', fit);
    setTimeout(fit, 60);
    return function () { window.removeEventListener('resize', fit); if (ro) ro.disconnect(); };
  };
  /* ---------------------------------------------------------------- the readiness radar (#check) */
  // PX.radar(rows, opts) -> SVG string. rows = [{code, title, score, of}] (one spoke each, clockwise from the top).
  // Full spokes are teal; any spoke short of full is a weak area and is drawn in brass. Themes itself (CSS vars).
  PX.radar = function (rows, opts) {
    rows = rows || []; opts = opts || {};
    var n = rows.length || 1, W = 340, H = 290, cx = W / 2, cy = H / 2 + 2, R = 96;
    var pt = function (i, f) {
      var a = -Math.PI / 2 + i * 2 * Math.PI / n;
      return [cx + Math.cos(a) * R * f, cy + Math.sin(a) * R * f];
    };
    var ring = function (f) {
      var p = [];
      for (var i = 0; i < n; i++) p.push(pt(i, f).map(function (v) { return v.toFixed(1); }).join(','));
      return '<polygon points="' + p.join(' ') + '" fill="none" stroke="var(--c-line)" stroke-width="1"/>';
    };
    var s = '<svg class="px-radar-svg" viewBox="0 0 ' + W + ' ' + H + '" width="100%" role="img" aria-label="' +
      esc(opts.label || ('Readiness by program: ' + rows.map(function (r) { return r.title + ' ' + r.score + ' of ' + r.of; }).join(', '))) + '">';
    s += ring(1) + ring(0.5);
    for (var i = 0; i < n; i++) {
      var e = pt(i, 1);
      s += '<line x1="' + cx + '" y1="' + cy + '" x2="' + e[0].toFixed(1) + '" y2="' + e[1].toFixed(1) + '" stroke="var(--c-line)" stroke-width="1"/>';
    }
    var poly = [];
    rows.forEach(function (r, i) { poly.push(pt(i, Math.max(0.06, (r.score || 0) / (r.of || 1))).map(function (v) { return v.toFixed(1); }).join(',')); });
    var anim = reduced() ? '' : ' class="px-radar-shape"';
    s += '<polygon' + anim + ' points="' + poly.join(' ') + '" fill="color-mix(in srgb, var(--c-brand) 16%, transparent)" stroke="var(--c-brand)" stroke-width="2" stroke-linejoin="round"/>';
    rows.forEach(function (r, i) {
      var weak = (r.score || 0) < (r.of || 1), p = pt(i, Math.max(0.06, (r.score || 0) / (r.of || 1))), l = pt(i, 1.18);
      s += '<circle cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="' + (weak ? 5.5 : 4.5) + '" fill="' + (weak ? 'var(--c-accent)' : 'var(--c-brand)') + '" stroke="var(--c-surface)" stroke-width="2"/>';
      var anchor = Math.abs(l[0] - cx) < 8 ? 'middle' : (l[0] > cx ? 'start' : 'end');
      s += '<text x="' + l[0].toFixed(1) + '" y="' + (l[1] + 4).toFixed(1) + '" text-anchor="' + anchor + '" font-family="JetBrains Mono, ui-monospace, monospace" font-size="12" font-weight="700" fill="' +
        (weak ? 'var(--c-accent-text)' : 'var(--c-muted)') + '">' + esc(r.code) + ' ' + (r.score || 0) + '/' + (r.of || 1) + '</text>';
    });
    return s + '</svg>';
  };
  /* ---------------------------------------------------------------- the Watch section: YouTube loads only after a press */
  if (!window.__ytFilm) {
    window.__ytFilm = true;
    document.addEventListener('click', function (e) {
      var b = e.target && e.target.closest ? e.target.closest('[data-yt-film]') : null;
      if (!b) return;
      var f = document.createElement('iframe');
      f.src = 'https://www.youtube-nocookie.com/embed/' + b.getAttribute('data-yt-film') + '?autoplay=1&rel=0&playsinline=1';
      f.title = b.getAttribute('data-yt-title') || 'Video';
      f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
      f.allowFullscreen = true;
      f.referrerPolicy = 'strict-origin-when-cross-origin';
      b.parentNode.replaceChild(f, b);
    });
  }
})();
