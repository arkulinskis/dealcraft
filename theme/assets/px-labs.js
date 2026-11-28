/* px-labs.js: the five hands-on business-development labs (they run entirely in the browser; nothing is sent anywhere).
   PX.lab(el, id, onDone)  mounts lab `id` ('funnel' | 'tam' | 'zopa' | 'unit' | 'forecast') into el and returns a
                            destroy function. onDone(score, detailJson) is called when the learner reaches the goal (once per mount).
   PX.labTest              pure functions for tests: funnelModel/funnelOk, tamModel/tamOk, zopaBuyer/zopaRound/zopaOk,
                            unitModel/unitOk, fcPipeline/fcProb/fcOutcome/fcModel/fcOk (+ the constants FUN, TAM, ZP, UNIT, FC).
   Every company, deal and market figure in these labs is made up for the exercise.
   Python wraps it in Components/LabStage. */
(function () {
  'use strict';
  var PX = window.PX = window.PX || {};
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function money(n) { return '$' + Math.round(n).toLocaleString('en-US'); }
  function num(n) { return Math.round(n).toLocaleString('en-US'); }
  function pct(x, d) { return (Math.round(x * 100 * Math.pow(10, d || 0)) / Math.pow(10, d || 0)) + '%'; }
  function big(n) {                    // $12.4M, $850k
    var a = Math.abs(n);
    if (a >= 1e9) return '$' + (Math.round(n / 1e8) / 10) + 'B';
    if (a >= 1e6) return '$' + (Math.round(n / 1e5) / 10) + 'M';
    if (a >= 1e4) return '$' + Math.round(n / 1e3) + 'k';
    return money(n);
  }
  function clamp(x, a, b) { return Math.max(a, Math.min(b, x)); }
  var uid = 0;
  function id(p) { uid += 1; return 'lab-' + p + '-' + uid; }
  function rng(seed) {                 // mulberry32: a small seeded random generator, so results repeat
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function slider(key, label, hint, min, max, step, value) {
    var i = id(key);
    return '<div class="lab-sl"><label for="' + i + '"><b>' + label + '</b>' + (hint ? '<small>' + hint + '</small>' : '') + '</label>' +
      '<div class="row"><input type="range" id="' + i + '" min="' + min + '" max="' + max + '" step="' + step + '" value="' + value + '" data-k="' + key + '"><output data-o="' + key + '"></output></div></div>';
  }
  /* A small line chart. series: [{pts: [y...], cls, label, dash}], opts: {ymax, ymin, xlabel(i), target, w, h, aria} */
  function chart(series, opts) {
    var W = opts.w || 520, H = opts.h || 220, L = 52, R = 12, T = 12, B = 28;
    var n = series[0].pts.length, ymin = opts.ymin || 0;
    var ymax = opts.ymax || Math.max.apply(null, series.map(function (s) { return Math.max.apply(null, s.pts); }).concat([opts.target || 0])) * 1.08 || 1;
    function X(i) { return L + (W - L - R) * (n <= 1 ? 0 : i / (n - 1)); }
    function Y(v) { return T + (H - T - B) * (1 - (v - ymin) / (ymax - ymin)); }
    var out = '';
    for (var g = 0; g <= 4; g++) {
      var v = ymin + (ymax - ymin) * g / 4;
      out += '<line class="ch-grid" x1="' + L + '" y1="' + Y(v) + '" x2="' + (W - R) + '" y2="' + Y(v) + '"/>' +
        '<text class="ch-ax" x="' + (L - 6) + '" y="' + (Y(v) + 4) + '" text-anchor="end">' + (opts.yfmt ? opts.yfmt(v) : num(v)) + '</text>';
    }
    var every = Math.max(1, Math.round(n / 6));
    for (var i = 0; i < n; i += every) {
      out += '<text class="ch-ax" x="' + X(i) + '" y="' + (H - 8) + '" text-anchor="middle">' + esc(opts.xlabel ? opts.xlabel(i) : i) + '</text>';
    }
    if (opts.target) out += '<line class="ch-target" x1="' + L + '" y1="' + Y(opts.target) + '" x2="' + (W - R) + '" y2="' + Y(opts.target) + '"/>';
    if (opts.vline != null) out += '<line class="ch-v" x1="' + opts.vline + '" y1="' + T + '" x2="' + opts.vline + '" y2="' + (H - B) + '"/>';
    series.forEach(function (s) {
      var d = s.pts.map(function (v, j) { return (j ? 'L' : 'M') + X(j).toFixed(1) + ' ' + Y(Math.max(ymin, Math.min(ymax, v))).toFixed(1); }).join('');
      out += '<path class="ch-line ' + (s.cls || '') + '" d="' + d + '"' + (s.dash ? ' stroke-dasharray="5 4"' : '') + '/>';
    });
    var legend = '<div class="ch-legend">' + series.map(function (s) { return '<span><i class="' + (s.cls || '') + '"></i>' + esc(s.label) + '</span>'; }).join('') +
      (opts.target ? '<span><i class="ch-tgt"></i>' + esc(opts.targetLabel || 'Target') + '</span>' : '') + '</div>';
    return '<svg class="lab-chart" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(opts.aria || 'Chart') + '">' + out + '</svg>' + legend;
  }
  function wire(el, onInput) {
    function h(e) { if (e.target.getAttribute && e.target.getAttribute('data-k')) onInput(e); }
    el.addEventListener('input', h);
    el.addEventListener('change', h);
    return function () { el.removeEventListener('input', h); el.removeEventListener('change', h); };
  }
  function bars(rows) {                // rows: [[cls 'u'|'a'|'e', share 0..1, label]], drawn with the .pyr-row bars
    return rows.map(function (r) {
      return '<div class="pyr-row pyr-' + r[0] + '"><i style="transform:scaleX(' + clamp(r[1], 0.02, 1).toFixed(3) + ')"></i><span>' + esc(r[2]) + '</span></div>';
    }).join('');
  }
  function checks(list) {              // list: [[ok, text]]
    return list.map(function (c) { return '<li class="' + (c[0] ? 'ok' : '') + '"><b>' + esc(c[1]) + '</b></li>'; }).join('');
  }

  /* ================================================================ funnel: pipeline math
     Start (fails): outreach-to-meeting 2%, meeting-to-opportunity 35%, win rate 35%, 100 touches per rep a week.
     One passing setting: outreach-to-meeting 8%, meeting-to-opportunity 60%, win rate 30%, 80 touches per rep a week
       (24 deals, 80 opportunities, 134 meetings, 1,667 touches needed vs 2,080 capacity, coverage 4.2x). */
  var FUN = { target: 600000, deal: 25000, reps: 2, weeks: 13, fresh: 80, maxWin: 0.30, minCoverage: 3,
              start: { o2m: 2, m2o: 35, win: 35, t: 100 } };
  // Above `fresh` touches per rep a week, messages get generic and the reply rate falls with the square root of the extra volume.
  function funnelEff(o2m, t) { return o2m * (t <= FUN.fresh ? 1 : Math.sqrt(FUN.fresh / t)); }
  function funnelModel(o2m, m2o, win, t) {          // rates as fractions (0.08), t = touches per rep per week
    var deals = Math.ceil(FUN.target / FUN.deal);
    var opps = deals / win, meetings = opps / m2o, eff = funnelEff(o2m, t);
    var need = meetings / eff, capacity = t * FUN.reps * FUN.weeks;
    var madeOpps = capacity * eff * m2o, pipeline = madeOpps * FUN.deal;
    return { deals: deals, opps: opps, meetings: meetings, effRate: eff, touchesNeeded: need, capacity: capacity,
             pipeline: pipeline, coverage: pipeline / FUN.target, dealsMade: madeOpps * win, win: win, feasible: capacity >= need };
  }
  function funnelOk(m) { return m.feasible && m.win <= FUN.maxWin && m.coverage >= FUN.minCoverage; }
  function labFunnel(el, done) {
    var st = { o2m: FUN.start.o2m, m2o: FUN.start.m2o, win: FUN.start.win, t: FUN.start.t }, fired = false;
    el.innerHTML = '<div class="lab lab-fun"><div class="lab-brief"><b>The setup:</b> your team of ' + FUN.reps + ' reps must add <b>' + money(FUN.target) +
      '</b> of new revenue this quarter (' + FUN.weeks + ' weeks) at an average deal of <b>' + money(FUN.deal) + '</b>. Work backwards from the target: ' +
      'deals, then opportunities, then meetings, then the outreach touches it takes. Make the plan add up without pretending to win more than 30% of opportunities.</div>' +
      '<div class="lab-cols"><div class="lab-ctl">' +
      slider('o2m', 'Outreach to meeting', 'share of touches (email, call, message) that book a meeting', 1, 12, 0.5, st.o2m) +
      slider('m2o', 'Meeting to opportunity', 'share of first meetings that become a qualified opportunity', 20, 70, 5, st.m2o) +
      slider('win', 'Win rate', 'share of opportunities that close; B2B teams rarely sustain more than 30%', 10, 45, 1, st.win) +
      slider('t', 'Touches per rep a week', 'above ' + FUN.fresh + ' a week, messages get generic and reply rates fall', 20, 200, 10, st.t) +
      '<p class="small muted">Goal: capacity covers the touches the plan needs, win rate at 30% or less, and the pipeline your capacity creates is at least 3x the target.</p></div>' +
      '<div class="lab-out"><div class="lab-pyr-shape" data-r="shape" aria-hidden="true"></div><div class="lab-kpis four">' +
      '<div><span>Deals needed</span><b data-r="deals"></b><small>' + money(FUN.target) + ' / ' + money(FUN.deal) + '</small></div>' +
      '<div><span>Touches needed</span><b data-r="need"></b><small>this quarter</small></div>' +
      '<div><span>Touch capacity</span><b data-r="cap"></b><small>' + FUN.reps + ' reps x ' + FUN.weeks + ' weeks</small></div>' +
      '<div><span>Pipeline coverage</span><b data-r="cov"></b><small>goal: 3x or more</small></div></div>' +
      '<ul class="lab-checks" data-r="checks"></ul><div data-r="chart"></div><p class="lab-verdict" data-r="verdict" role="status"></p></div></div></div>';
    function q(s) { return el.querySelector(s); }
    function draw() {
      q('[data-o=o2m]').textContent = st.o2m + '%';
      q('[data-o=m2o]').textContent = st.m2o + '%';
      q('[data-o=win]').textContent = st.win + '%';
      q('[data-o=t]').textContent = num(st.t);
      var m = funnelModel(st.o2m / 100, st.m2o / 100, st.win / 100, st.t);
      var top = Math.max(m.touchesNeeded, m.capacity);
      q('[data-r=shape]').innerHTML = bars([
        ['e', Math.sqrt(m.touchesNeeded / top), num(m.touchesNeeded) + ' touches'],
        ['a', Math.sqrt(m.meetings / top), num(Math.ceil(m.meetings)) + ' meetings'],
        ['a', Math.sqrt(m.opps / top), num(Math.ceil(m.opps)) + ' opportunities'],
        ['u', Math.sqrt(m.deals / top), m.deals + ' deals']]);
      q('[data-r=deals]').textContent = m.deals;
      q('[data-r=need]').textContent = num(m.touchesNeeded);
      q('[data-r=cap]').textContent = num(m.capacity);
      q('[data-r=cov]').textContent = (Math.round(m.coverage * 10) / 10) + 'x';
      q('[data-r=checks]').innerHTML = checks([
        [m.feasible, m.feasible ? 'Capacity covers the plan' : 'Short by ' + num(m.touchesNeeded - m.capacity) + ' touches'],
        [m.win <= FUN.maxWin, 'Win rate ' + st.win + '% (goal: 30% or less)'],
        [m.coverage >= FUN.minCoverage, 'Pipeline created: ' + big(m.pipeline) + ' (' + (Math.round(m.coverage * 10) / 10) + 'x the target)']]);
      var pts = [], pts2 = [], xs = [];
      for (var t = 20; t <= 200; t += 10) {
        xs.push(t);
        pts.push(funnelModel(st.o2m / 100, st.m2o / 100, st.win / 100, t).dealsMade);
        pts2.push(funnelModel(Math.min(0.2, st.o2m / 100 + 0.02), st.m2o / 100, st.win / 100, t).dealsMade);
      }
      q('[data-r=chart]').innerHTML = chart([{ pts: pts, cls: 's1', label: 'Deals your capacity produces' }, { pts: pts2, cls: 's2', label: 'Same, with outreach to meeting +2 points', dash: true }],
        { target: m.deals, targetLabel: m.deals + ' deals needed', xlabel: function (i) { return xs[i]; },
          aria: 'Deals produced in a quarter as touches per rep per week grow from 20 to 200, now and with a 2-point better outreach-to-meeting rate' });
      var ok = funnelOk(m), v = q('[data-r=verdict]');
      v.className = 'lab-verdict ' + (ok ? 'ok' : '');
      if (ok) v.textContent = 'The plan adds up: ' + num(m.touchesNeeded) + ' touches needed against ' + num(m.capacity) + ' you can make, at a believable win rate. Notice what moved it: better targeting and better first meetings, not more volume.';
      else if (m.win > FUN.maxWin) v.textContent = 'A ' + st.win + '% win rate makes the maths easy and the quarter fragile. Plan at 30% or less, and find the deals earlier in the funnel.';
      else if (!m.feasible && st.t > FUN.fresh) v.textContent = 'More touches past ' + FUN.fresh + ' a week mostly add noise: the reply rate drops as messages get generic (see the flat curve). Improve outreach to meeting and meeting to opportunity instead.';
      else if (!m.feasible) v.textContent = 'You need ' + num(m.touchesNeeded) + ' touches and can make ' + num(m.capacity) + '. Each point of early-stage conversion cuts the touches needed for every deal downstream.';
      else v.textContent = 'Feasible, but the pipeline is only ' + (Math.round(m.coverage * 10) / 10) + 'x the target. One slipped deal and the quarter is gone. Lift conversion until coverage reaches 3x.';
      if (ok && !fired && done) { fired = true; done(100, JSON.stringify({ o2m: st.o2m, m2o: st.m2o, win: st.win, t: st.t, coverage: Math.round(m.coverage * 10) / 10 })); }
    }
    var stop = wire(el, function (e) { st[e.target.getAttribute('data-k')] = +e.target.value; draw(); });
    draw();
    return stop;
  }

  /* ================================================================ tam: market sizing, top-down versus bottom-up
     Start (fails): 300,000 clinics, 100% reachable, 20% win share, $6,000 a year, top-down share 5%.
     One passing setting: 200,000 clinics, 40% reachable (SAM), 5% win share (SOM), $3,000 a year, top-down share 0.5%
       (bottom-up SOM $12M = 4,000 clinics; top-down $15M; 1.25x apart). */
  var TAM = { reported: 3e9, band: [4e6, 20e6], clinics: [150000, 250000], maxSam: 60, maxSom: 8, price: [1200, 4800],
              start: { clinics: 300000, sam: 100, som: 20, price: 6000, td: 5 } };
  function tamModel(clinics, samPct, somPct, price, tdPct) {
    var tam = clinics * price, sam = tam * samPct / 100, som = sam * somPct / 100, topDown = TAM.reported * tdPct / 100;
    return { clinics: clinics, samPct: samPct, somPct: somPct, price: price, tdPct: tdPct,
             tam: tam, sam: sam, som: som, customers: clinics * samPct / 100 * somPct / 100, topDown: topDown,
             ratio: Math.max(som, topDown) / Math.max(1, Math.min(som, topDown)) };
  }
  function tamChecks(m) {
    return { clinics: m.clinics >= TAM.clinics[0] && m.clinics <= TAM.clinics[1], sam: m.samPct <= TAM.maxSam, som: m.somPct <= TAM.maxSom,
             price: m.price >= TAM.price[0] && m.price <= TAM.price[1], band: m.som >= TAM.band[0] && m.som <= TAM.band[1], agree: m.ratio <= 2 };
  }
  function tamOk(m) { var c = tamChecks(m); return c.clinics && c.sam && c.som && c.price && c.band && c.agree; }
  function labTam(el, done) {
    var st = { clinics: TAM.start.clinics, sam: TAM.start.sam, som: TAM.start.som, price: TAM.start.price, td: TAM.start.td }, fired = false;
    el.innerHTML = '<div class="lab lab-tam"><div class="lab-brief"><b>The setup:</b> ChairTime (a made-up company) sells online scheduling software to dental clinics ' +
      'in Canada and the US. An investor asks how big the opportunity is. The <b>top-down</b> answer takes a reported market figure (here a made-up ' + big(TAM.reported) +
      ' for "dental software") and claims a share of it. The <b>bottom-up</b> answer counts clinics, how many you can reach, how many you can win, and what each pays. ' +
      'The clinic counts here are rough assumptions for the exercise, not real statistics.</div><div class="lab-cols"><div class="lab-ctl">' +
      slider('clinics', 'Dental clinics in Canada and the US', 'rough assumption; this exercise treats 150,000 to 250,000 as defensible', 50000, 400000, 10000, st.clinics) +
      slider('sam', 'Reachable share (SAM)', 'clinics that fit: enough chairs, no locked-in system, your languages', 10, 100, 5, st.sam) +
      slider('som', 'Win share of SAM in 3 years (SOM)', 'what your team can realistically sign', 1, 30, 0.5, st.som) +
      slider('price', 'Price per clinic per year', 'a scheduling tool, not a full practice system', 600, 12000, 300, st.price) +
      slider('td', 'Top-down: share of the reported market you claim', 'the "we only need 1%" slide', 0.1, 10, 0.1, st.td) +
      '<p class="small muted">Goal: a bottom-up SOM between ' + big(TAM.band[0]) + ' and ' + big(TAM.band[1]) + ' built from defensible assumptions, and top-down within 2x of it.</p></div>' +
      '<div class="lab-out"><div class="lab-pyr-shape" data-r="shape" aria-hidden="true"></div><div class="lab-kpis">' +
      '<div><span>Bottom-up SOM</span><b data-r="som"></b><small data-r="cust"></small></div>' +
      '<div><span>Top-down</span><b data-r="td"></b><small data-r="ratio"></small></div></div>' +
      '<ul class="lab-checks" data-r="checks"></ul><p class="lab-verdict" data-r="verdict" role="status"></p></div></div></div>';
    function q(s) { return el.querySelector(s); }
    function draw() {
      q('[data-o=clinics]').textContent = num(st.clinics);
      q('[data-o=sam]').textContent = st.sam + '%';
      q('[data-o=som]').textContent = st.som + '%';
      q('[data-o=price]').textContent = money(st.price);
      q('[data-o=td]').textContent = (Math.round(st.td * 10) / 10) + '%';
      var m = tamModel(st.clinics, st.sam, st.som, st.price, st.td), c = tamChecks(m);
      var top = Math.max(m.tam, m.topDown);
      q('[data-r=shape]').innerHTML = bars([['a', Math.sqrt(m.tam / top), 'TAM ' + big(m.tam)], ['a', Math.sqrt(m.sam / top), 'SAM ' + big(m.sam)],
        ['u', Math.sqrt(m.som / top), 'SOM ' + big(m.som)], ['e', Math.sqrt(m.topDown / top), 'Top-down ' + big(m.topDown)]]);
      q('[data-r=som]').textContent = big(m.som);
      q('[data-r=cust]').textContent = num(m.customers) + ' clinics x ' + money(st.price) + ' a year';
      q('[data-r=td]').textContent = big(m.topDown);
      q('[data-r=ratio]').textContent = (Math.round(m.ratio * 10) / 10) + 'x apart (goal: 2x or less)';
      q('[data-r=checks]').innerHTML = checks([
        [c.clinics, 'Clinic count ' + num(st.clinics) + (c.clinics ? ' is in the defensible range' : ' is outside 150,000 to 250,000')],
        [c.sam, 'Reachable share ' + st.sam + '%' + (c.sam ? '' : ': not every clinic fits; 60% or less')],
        [c.som, 'Win share ' + st.som + '%' + (c.som ? '' : ': more than 8% in 3 years is a stretch for a new vendor')],
        [c.price, 'Price ' + money(st.price) + (c.price ? ' a year' : ': outside $1,200 to $4,800 for a scheduling tool')],
        [c.band, 'SOM ' + big(m.som) + (c.band ? ' is in the sensible band' : ' is outside ' + big(TAM.band[0]) + ' to ' + big(TAM.band[1]))],
        [c.agree, 'Top-down and bottom-up ' + (Math.round(m.ratio * 10) / 10) + 'x apart']]);
      var ok = tamOk(m), v = q('[data-r=verdict]');
      v.className = 'lab-verdict ' + (ok ? 'ok' : '');
      if (ok) v.textContent = 'Defensible: ' + num(m.customers) + ' clinics at ' + money(st.price) + ' is a number you can explain line by line, and the top-down figure agrees as a sanity check. Lead with the bottom-up number; investors poke holes in the "1% of a big market" slide.';
      else if (!(c.clinics && c.sam && c.som && c.price)) v.textContent = 'Each red line is an assumption a sceptical buyer or investor will challenge. Bottom-up only works when every input survives a "how do you know?"';
      else if (!c.band) v.textContent = 'Every input looks plausible, yet the SOM lands at ' + big(m.som) + '. Check them together: is that many clinics at that price really winnable in 3 years?';
      else v.textContent = 'The two methods disagree by ' + (Math.round(m.ratio * 10) / 10) + 'x. The top-down share is the easy one to fudge, which is exactly why the bottom-up count is the number to defend.';
      if (ok && !fired && done) { fired = true; done(100, JSON.stringify({ clinics: st.clinics, sam: st.sam, som: st.som, price: st.price, td: st.td, somUsd: Math.round(m.som) })); }
    }
    var stop = wire(el, function (e) { st[e.target.getAttribute('data-k')] = +e.target.value; draw(); });
    draw();
    return stop;
  }

  /* ================================================================ zopa: one negotiation round
     Start (fails): walk-away $90,000 (below the $95,000 BATNA), anchor $125,000, first concession $10,000, 4 concessions, each 100% of the last.
     One passing setting (first buyer, try 1, and every buyer seed tested): walk-away $100,000, anchor $150,000,
       first concession $10,000, 4 concessions, each 50% of the last. */
  var ZP = { list: 120000, batna: 95000, walk: 1.35, tries: 3, goal: 0.55, seed: 7,
             start: { res: 90000, anchor: 125000, step: 10000, steps: 4, shrink: 100 } };
  function zopaBuyer(seed) {                         // the buyer's hidden walk-away and how low they open
    var r = rng(seed);
    return { reservation: Math.round((115000 + r() * 25000) / 500) * 500, open: 0.6 + r() * 0.06 };
  }
  /* p: {res, anchor, step, steps, shrink (fraction, 1 = equal steps)}. Rule-based buyer:
     - walks away from an anchor more than 35% above what they can pay (not credible);
     - opens lower when you anchor low, higher when you anchor boldly (anchoring);
     - each round moves toward their own limit, faster when your concessions shrink (it reads as "near the floor"),
       slower when they stay the same size or grow (it reads as "plenty of room left");
     - accepts any offer at or under their current counter; after your last offer, splits the difference if your
       offer fits their budget, otherwise makes a final offer you take if it clears your walk-away. */
  function zopaRound(p, buyer, trySeed) {
    var Rb = buyer.reservation, r = rng(trySeed), hist = [];
    var out = { buyerMax: Rb, zopa: Math.max(0, Rb - ZP.batna), hist: hist, deal: false, price: null, reason: '' };
    function fin(price, reason) {
      out.reason = reason;
      if (price != null) { out.deal = true; out.price = Math.round(price / 100) * 100; out.capture = out.zopa ? (out.price - ZP.batna) / out.zopa : 0; }
      return out;
    }
    if (p.anchor > Rb * ZP.walk) { hist.push({ s: p.anchor, b: null }); return fin(null, 'anchor'); }
    var pull = clamp((p.anchor - Rb * 0.9) / (Rb * 0.45), 0, 1);
    var B = Rb * (buyer.open + 0.12 * pull) * (0.99 + r() * 0.02);
    var S = p.anchor, lastC = null;
    for (var k = 0; k <= p.steps; k++) {
      if (S <= B) { hist.push({ s: S, b: S }); return fin(S, 'accepted'); }
      hist.push({ s: S, b: B });
      if (k === p.steps) break;
      var want = lastC === null ? p.step : lastC * p.shrink;
      var nS = Math.max(p.res, S - want), c = S - nS;
      var g = lastC === null ? 0.3 : (lastC <= 0 ? 0.5 : clamp(0.2 + 0.5 * (1 - c / lastC), 0.08, 0.5));
      B = B + g * (Rb - B);
      S = nS; lastC = c;
    }
    if (S <= Rb) return fin(Math.max(p.res, (S + B) / 2), 'split');
    if (B >= p.res) return fin(B, 'final');
    return fin(null, p.res > Rb ? 'nozopa' : 'gap');
  }
  function zopaOk(m, res) { return !!(m.deal && res >= ZP.batna && m.price >= res && m.capture >= ZP.goal); }
  function labZopa(el, done) {
    var st = { res: ZP.start.res, anchor: ZP.start.anchor, step: ZP.start.step, steps: ZP.start.steps, shrink: ZP.start.shrink };
    var buyerNo = 0, tries = 0, fired = false, last = null;
    el.innerHTML = '<div class="lab lab-zopa"><div class="lab-brief"><b>The setup:</b> you sell a support contract listed at <b>' + money(ZP.list) + ' a year</b>. ' +
      'Your BATNA, the best thing you can do without this deal, is another client who would sign at <b>' + money(ZP.batna) + '</b>. The buyer has a hidden ' +
      'budget ceiling somewhere between $115,000 and $140,000. Set your walk-away, your opening anchor and how you concede, then run the round. You get ' + ZP.tries + ' tries with this buyer.</div>' +
      '<div class="lab-cols"><div class="lab-ctl">' +
      slider('res', 'Your walk-away price', 'set it from your BATNA: never accept less than your alternative', 80000, 130000, 1000, st.res) +
      slider('anchor', 'Your opening anchor', 'bold works, but far above their ceiling looks unserious', 110000, 200000, 1000, st.anchor) +
      slider('step', 'First concession', '', 2000, 25000, 1000, st.step) +
      slider('steps', 'Number of concessions', '', 1, 6, 1, st.steps) +
      slider('shrink', 'Each concession as a share of the last', '100% = equal steps, 50% = halving each time', 40, 120, 10, st.shrink) +
      '<div class="ui-row"><button type="button" class="ui-btn primary" data-act="run"></button><button type="button" class="ui-btn ghost" data-act="new" hidden>New buyer</button></div>' +
      '<p class="small muted">Goal: a deal at or above your walk-away (which must be at least your BATNA) that captures 55% or more of the ZOPA, the zone between your BATNA and their ceiling, within ' + ZP.tries + ' tries.</p></div>' +
      '<div class="lab-out"><div class="lab-kpis"><div><span>Deal price</span><b data-r="price">-</b><small data-r="tries"></small></div>' +
      '<div><span>Your share of the ZOPA</span><b data-r="cap">-</b><small>goal: 55% or more</small></div></div>' +
      '<div data-r="zopa"></div><div data-r="chart"></div><p class="lab-verdict" data-r="verdict" role="status"></p></div></div></div>';
    function q(s) { return el.querySelector(s); }
    function params() { return { res: st.res, anchor: st.anchor, step: st.step, steps: st.steps, shrink: st.shrink / 100 }; }
    function sliders() {
      q('[data-o=res]').textContent = big(st.res);
      q('[data-o=anchor]').textContent = big(st.anchor);
      q('[data-o=step]').textContent = big(st.step);
      q('[data-o=steps]').textContent = st.steps;
      q('[data-o=shrink]').textContent = st.shrink + '%';
      var run = q('[data-act=run]');
      run.textContent = tries >= ZP.tries ? 'No tries left' : 'Run the round (try ' + (tries + 1) + ' of ' + ZP.tries + ')';
      run.disabled = tries >= ZP.tries || fired;
      q('[data-act=new]').hidden = !(tries >= ZP.tries || fired);
      q('[data-r=tries]').textContent = 'buyer ' + (buyerNo + 1) + ', ' + tries + ' of ' + ZP.tries + ' tries used';
    }
    function show(m) {
      var p = params();
      q('[data-r=price]').textContent = m.deal ? money(m.price) : 'No deal';
      q('[data-r=cap]').textContent = m.deal ? pct(m.capture, 0) : '-';
      var lo = 80000, hi = 200000, w = hi - lo;
      function at(x) { return clamp((x - lo) / w * 100, 0, 100).toFixed(1); }
      q('[data-r=zopa]').innerHTML = '<div class="lab-bar" role="img" aria-label="ZOPA from ' + money(ZP.batna) + ' to ' + money(m.buyerMax) + (m.deal ? ', deal at ' + money(m.price) : ', no deal') + '">' +
        '<i style="margin-left:' + at(ZP.batna) + '%;width:' + (at(m.buyerMax) - at(ZP.batna)).toFixed(1) + '%"></i>' + (m.deal ? '<s style="left:' + at(m.price) + '%"></s>' : '') + '</div>' +
        '<dl class="lab-dl"><div><dt>ZOPA (revealed)</dt><dd>' + big(ZP.batna) + ' to ' + big(m.buyerMax) + '</dd></div>' +
        '<div><dt>Your surplus</dt><dd>' + (m.deal ? big(m.price - ZP.batna) : '-') + '</dd></div><div><dt>Buyer surplus</dt><dd>' + (m.deal ? big(m.buyerMax - m.price) : '-') + '</dd></div></dl>';
      if (m.hist.length >= 2) {
        q('[data-r=chart]').innerHTML = chart([{ pts: m.hist.map(function (h) { return h.s; }), cls: 's1', label: 'Your offers' },
          { pts: m.hist.map(function (h) { return h.b; }), cls: 's2', label: 'Buyer counters' }],
          { ymin: 60000, ymax: 200000, target: m.buyerMax, targetLabel: 'Buyer ceiling (revealed)', yfmt: big, xlabel: function (i) { return 'R' + (i + 1); },
            aria: 'Your offers and the buyer counters round by round' });
      } else q('[data-r=chart]').innerHTML = '';
      var ok = zopaOk(m, p.res), v = q('[data-r=verdict]');
      v.className = 'lab-verdict ' + (ok ? 'ok' : '');
      if (ok) v.textContent = 'Deal at ' + money(m.price) + ': you kept ' + pct(m.capture, 0) + ' of the zone. A bold anchor set the frame and shrinking concessions told the buyer you were near your limit, so they came up to meet you.';
      else if (m.reason === 'anchor') v.textContent = 'The buyer walked. ' + money(p.anchor) + ' was far above anything they could pay, so it read as unserious rather than bold. Anchor high, but within reach of a justification.';
      else if (m.reason === 'nozopa') v.textContent = 'No deal: your walk-away of ' + money(p.res) + ' is above the buyer\'s ceiling of ' + money(m.buyerMax) + '. There was no ZOPA at that price.';
      else if (!m.deal) v.textContent = 'No deal: the gap never closed. Their last offer was below your walk-away.';
      else if (p.res < ZP.batna) v.textContent = 'Your walk-away (' + money(p.res) + ') sits below your BATNA (' + money(ZP.batna) + '). You were ready to accept less than your alternative. Set it from the BATNA.';
      else if (p.anchor <= m.price + 5000 && m.reason === 'accepted') v.textContent = 'They said yes at once. When the first offer is accepted instantly, the anchor was too low.';
      else if (p.shrink >= 1) v.textContent = 'Deal at ' + money(m.price) + ', ' + pct(m.capture, 0) + ' of the zone. Equal-sized concessions signal plenty of room left, so the buyer waits you out. Make each concession smaller than the last.';
      else v.textContent = 'Deal at ' + money(m.price) + ', ' + pct(m.capture, 0) + ' of the zone. Try a bolder (but credible) anchor or smaller first concessions.';
      sliders();
      if (ok && !fired && done) { fired = true; sliders(); done(Math.max(60, 100 - 20 * (tries - 1)), JSON.stringify({ res: p.res, anchor: p.anchor, step: p.step, steps: p.steps, shrink: st.shrink, price: m.price, capture: Math.round(m.capture * 100), tries: tries })); }
    }
    function onClick(e) {
      var b = e.target.closest && e.target.closest('[data-act]');
      if (!b) return;
      if (b.getAttribute('data-act') === 'new') {
        buyerNo += 1; tries = 0; last = null;
        q('[data-r=price]').textContent = '-'; q('[data-r=cap]').textContent = '-';
        q('[data-r=zopa]').innerHTML = ''; q('[data-r=chart]').innerHTML = '';
        var v = q('[data-r=verdict]'); v.className = 'lab-verdict'; v.textContent = 'A new buyer with a different hidden ceiling. Three fresh tries.';
        sliders(); return;
      }
      if (tries >= ZP.tries || fired) return;
      tries += 1;
      var seed = ZP.seed + buyerNo * 101;
      last = zopaRound(params(), zopaBuyer(seed), seed * 10 + tries);
      show(last);
    }
    var stop = wire(el, function (e) { st[e.target.getAttribute('data-k')] = +e.target.value; sliders(); });
    el.addEventListener('click', onClick);
    sliders();
    q('[data-r=verdict]').textContent = 'Set your numbers and run the round. The buyer\'s ceiling is revealed afterwards.';
    return function () { stop(); el.removeEventListener('click', onClick); };
  }

  /* ================================================================ unit: unit economics
     Start (fails): $40,000 a month on sales and marketing, 20 new customers, $200 a month per customer, 60% gross margin, 4% monthly churn
       (CAC $2,000, LTV $3,000, LTV:CAC 1.5, payback 16.7 months).
     One passing setting: $40,000, 25 new customers, $250 a month, 75% margin, 2% churn (CAC $1,600, LTV $9,375, 5.9x, payback 8.5 months). */
  var UNIT = { minRatio: 3, maxPayback: 12, start: { spend: 40000, n: 20, arpa: 200, gm: 60, churn: 4 } };
  function unitModel(spend, n, arpa, gmPct, churnPct) {
    var cac = spend / n, gp = arpa * gmPct / 100, ltv = gp / (churnPct / 100);
    return { cac: cac, gpMonth: gp, ltv: ltv, ratio: ltv / cac, payback: cac / gp, lifetime: 100 / churnPct };
  }
  function unitOk(m) { return m.ratio >= UNIT.minRatio && m.payback <= UNIT.maxPayback; }
  function labUnit(el, done) {
    var st = { spend: UNIT.start.spend, n: UNIT.start.n, arpa: UNIT.start.arpa, gm: UNIT.start.gm, churn: UNIT.start.churn }, fired = false;
    el.innerHTML = '<div class="lab lab-unit"><div class="lab-brief"><b>The setup:</b> a small software company wants to raise its marketing budget. ' +
      'Before spending more, check that each customer is worth more than they cost to win. <b>CAC</b> = spend / new customers. <b>LTV</b> = monthly revenue per customer x gross margin / monthly churn. ' +
      '<b>Payback</b> = CAC / monthly gross profit per customer.</div><div class="lab-cols"><div class="lab-ctl">' +
      slider('spend', 'Sales and marketing spend a month', '', 5000, 100000, 1000, st.spend) +
      slider('n', 'New customers a month', '', 5, 200, 1, st.n) +
      slider('arpa', 'Revenue per customer a month', 'ARPA', 50, 2000, 10, st.arpa) +
      slider('gm', 'Gross margin', 'revenue left after hosting, support and payment fees', 40, 90, 1, st.gm) +
      slider('churn', 'Monthly churn', 'share of customers who cancel each month', 0.5, 10, 0.5, st.churn) +
      '<p class="small muted">Goal: LTV:CAC of 3 or more and CAC payback in 12 months or less.</p></div>' +
      '<div class="lab-out"><div class="lab-kpis four">' +
      '<div><span>CAC</span><b data-r="cac"></b><small>cost to win one customer</small></div>' +
      '<div><span>LTV</span><b data-r="ltv"></b><small data-r="life"></small></div>' +
      '<div><span>LTV:CAC</span><b data-r="ratio"></b><small>goal: 3 or more</small></div>' +
      '<div><span>Payback</span><b data-r="pay"></b><small>goal: 12 months or less</small></div></div>' +
      '<div data-r="chart"></div><p class="lab-verdict" data-r="verdict" role="status"></p></div></div></div>';
    function q(s) { return el.querySelector(s); }
    function draw() {
      q('[data-o=spend]').textContent = big(st.spend);
      q('[data-o=n]').textContent = num(st.n);
      q('[data-o=arpa]').textContent = money(st.arpa);
      q('[data-o=gm]').textContent = st.gm + '%';
      q('[data-o=churn]').textContent = st.churn + '%';
      var m = unitModel(st.spend, st.n, st.arpa, st.gm, st.churn);
      q('[data-r=cac]').textContent = money(m.cac);
      q('[data-r=ltv]').textContent = money(m.ltv);
      q('[data-r=life]').textContent = 'average life about ' + num(m.lifetime) + ' months';
      q('[data-r=ratio]').textContent = (Math.round(m.ratio * 10) / 10) + 'x';
      q('[data-r=pay]').textContent = (Math.round(m.payback * 10) / 10) + ' mo';
      var pts = [], cum = 0, alive = 1;
      for (var i = 0; i <= 36; i++) { pts.push(cum); cum += m.gpMonth * alive; alive *= 1 - st.churn / 100; }
      q('[data-r=chart]').innerHTML = chart([{ pts: pts, cls: 's1', label: 'Gross profit from one new customer, after churn' }],
        { target: m.cac, targetLabel: 'CAC ' + money(m.cac), yfmt: big, xlabel: function (i) { return 'm' + i; },
          aria: 'Cumulative gross profit from one customer over 36 months, adjusted for churn, against the cost to acquire them' });
      var ok = unitOk(m), v = q('[data-r=verdict]');
      v.className = 'lab-verdict ' + (ok ? 'ok' : '');
      if (ok) v.textContent = 'Healthy: each customer returns ' + (Math.round(m.ratio * 10) / 10) + 'x what they cost and pays back in ' + (Math.round(m.payback * 10) / 10) + ' months. Now more spend grows the business instead of burning cash. (The simple payback ignores churn; the curve shows the churn-adjusted view.)';
      else if (m.ratio < UNIT.minRatio && m.payback > UNIT.maxPayback) v.textContent = 'Each customer costs ' + money(m.cac) + ' and returns ' + money(m.ltv) + ' over their life. Spending more would lose money faster. Lower churn and higher margin lift LTV; better targeting lowers CAC.';
      else if (m.ratio < UNIT.minRatio) v.textContent = 'Payback is fine but LTV:CAC is ' + (Math.round(m.ratio * 10) / 10) + 'x: customers leave too soon. Churn is usually the cheapest lever.';
      else v.textContent = 'LTV:CAC looks good, but it takes ' + (Math.round(m.payback * 10) / 10) + ' months to earn back each CAC. A small company runs out of cash waiting. Raise price or margin, or lower CAC.';
      if (ok && !fired && done) { fired = true; done(100, JSON.stringify({ spend: st.spend, n: st.n, arpa: st.arpa, gm: st.gm, churn: st.churn, ratio: Math.round(m.ratio * 10) / 10, payback: Math.round(m.payback * 10) / 10 })); }
    }
    var stop = wire(el, function (e) { st[e.target.getAttribute('data-k')] = +e.target.value; draw(); });
    draw();
    return stop;
  }

  /* ================================================================ forecast: call the quarter
     Start (fails): the rep's gut call, by stage only (Proposal and later = commit, Demo = best case, Discovery = pipeline).
     One passing setting (every quarter in FC.quarters, first is seed 6): commit only the deals at Proposal or later that have a champion AND activity in the last
       14 days; other Proposal-or-later deals = best case; the rest = pipeline. */
  // A 12-deal quarter is noisy, so quarters are drawn from seeds where the evidence-based call lands within 10% and the
  // stage-only gut call over-commits: good judgment is what gets rewarded, not luck. Each deal's outcome is still a fair draw.
  var FC = { quarters: [6, 16, 18, 19, 20, 26, 31, 32], deals: 12, goal: 0.10,
             stages: [['Discovery', 0.03], ['Demo', 0.10], ['Proposal', 0.70], ['Negotiation', 0.85], ['Contract out', 0.97]],
             names: ['Northwind Dental', 'Bluefin Logistics', 'Maple Row Clinics', 'Harbor Analytics', 'Quill and Co', 'Cedar Freight', 'Lumen Studios',
                     'Pinecrest Schools', 'Orbit Labs', 'Kestrel Foods', 'Granite Health', 'Tidewater Hotels', 'Brightpath Legal', 'Copperline Energy',
                     'Silverleaf Retail', 'Aster Insurance'],
             cats: [['commit', 'Commit'], ['best', 'Best case'], ['pipeline', 'Pipeline'], ['omit', 'Omit']] };
  function fcPipeline(seed) {
    var r = rng(seed), names = FC.names.slice(), out = [];
    for (var i = names.length - 1; i > 0; i--) { var j = Math.floor(r() * (i + 1)), t = names[i]; names[i] = names[j]; names[j] = t; }
    for (var k = 0; k < FC.deals; k++) {
      var u = r(), stage = u < 0.12 ? 0 : u < 0.3 ? 1 : u < 0.6 ? 2 : u < 0.82 ? 3 : 4;
      out.push({ name: names[k], amount: (10 + Math.round(r() * 80)) * 1000, stage: stage, close: 5 + Math.floor(r() * 50),
                 days: 1 + Math.floor(Math.pow(r(), 1.4) * 45), champion: r() < 0.6 });
    }
    return out;
  }
  // The hidden truth: stage sets the base, then stale deals and deals without a champion slip.
  function fcProb(d) {
    var rec = d.days <= 14 ? 1 : d.days <= 30 ? 0.4 : 0.1;
    return Math.min(0.97, FC.stages[d.stage][1] * rec * (d.champion ? 1 : 0.25));
  }
  function fcOutcome(deals, seed) { var r = rng(seed * 7 + 3); return deals.map(function (d) { return r() < fcProb(d); }); }
  function fcGut(deals) { return deals.map(function (d) { return d.stage >= 2 ? 'commit' : d.stage === 1 ? 'best' : 'pipeline'; }); }
  function fcRule(deals) { return deals.map(function (d) { return d.stage >= 2 ? (d.champion && d.days <= 14 ? 'commit' : 'best') : 'pipeline'; }); }
  function fcModel(deals, cats, won) {
    var commit = 0, best = 0, actual = 0, expected = 0, slipped = 0;
    deals.forEach(function (d, i) {
      if (cats[i] === 'commit') { commit += d.amount; if (!won[i]) slipped += d.amount; }
      if (cats[i] === 'commit' || cats[i] === 'best') best += d.amount;
      if (won[i]) actual += d.amount;
      expected += d.amount * fcProb(d);
    });
    return { commit: commit, bestCase: best, actual: actual, expected: expected, slippedCommit: slipped,
             err: actual ? Math.abs(commit - actual) / actual : (commit ? 1 : 0) };
  }
  function fcOk(m) { return m.actual > 0 && m.err <= FC.goal; }
  function labForecast(el, done) {
    var quarter = 0, deals, cats, closed = false, fired = false;
    el.innerHTML = '<div class="lab lab-fc"><div class="lab-brief"><b>The setup:</b> it is mid-quarter and your manager wants your <b>commit</b>: the number you are ' +
      'confident will close. Here are your 12 open deals (all made up). Put each in a category: <b>Commit</b> (will close), <b>Best case</b> (could close), ' +
      '<b>Pipeline</b> (not this quarter) or <b>Omit</b>. Then close the quarter and see what really happened.</div>' +
      '<div class="lab-cols"><div class="lab-ctl"><div class="lab-kpis"><div><span>Your commit</span><b data-r="commit"></b><small data-r="best"></small></div>' +
      '<div><span>Actual</span><b data-r="actual">?</b><small data-r="err">after the quarter closes</small></div></div>' +
      '<div class="ui-row"><button type="button" class="ui-btn primary" data-act="close">Close the quarter</button><button type="button" class="ui-btn ghost" data-act="next" hidden>Next quarter</button></div>' +
      '<p class="small muted">Goal: commit within 10% of the actual closed revenue. Stage is a hint, not a promise: look at how recently the buyer engaged and whether someone inside is pushing for you.</p>' +
      '<p class="lab-verdict" data-r="verdict" role="status"></p></div>' +
      '<div class="lab-out"><h3 class="small" data-r="q"></h3><ol class="lab-answers" data-r="list"></ol></div></div></div>';
    function q(s) { return el.querySelector(s); }
    function qSeed() { return FC.quarters[quarter % FC.quarters.length]; }
    function load() {
      deals = fcPipeline(qSeed()); cats = fcGut(deals); closed = false;
      q('[data-r=q]').textContent = 'Quarter ' + (quarter + 1) + ': open deals';
      q('[data-r=list]').innerHTML = deals.map(function (d, i) {
        var sid = id('fc');
        return '<li data-i="' + i + '"><p><b>' + esc(d.name) + '</b> · ' + big(d.amount) + '</p>' +
          '<p class="small muted">' + FC.stages[d.stage][0] + ' · closes in ' + d.close + ' days · last activity ' + d.days + ' day' + (d.days === 1 ? '' : 's') + ' ago · ' +
          (d.champion ? 'champion: yes' : 'no champion') + '</p>' +
          '<label class="ui-field"><span>Category</span><select id="' + sid + '" data-fc="' + i + '">' + FC.cats.map(function (c) {
            return '<option value="' + c[0] + '"' + (cats[i] === c[0] ? ' selected' : '') + '>' + c[1] + '</option>';
          }).join('') + '</select></label><p class="small" data-res="' + i + '" hidden></p></li>';
      }).join('');
      q('[data-act=close]').hidden = false; q('[data-act=next]').hidden = true;
      q('[data-r=actual]').textContent = '?'; q('[data-r=err]').textContent = 'after the quarter closes';
      var v = q('[data-r=verdict]'); v.className = 'lab-verdict';
      v.textContent = quarter ? 'A new quarter, new deals. Same rules.' : 'The categories start as the rep\'s gut call, by stage alone. Change them, then close the quarter.';
      totals();
    }
    function totals() {
      var m = fcModel(deals, cats, deals.map(function () { return false; }));
      q('[data-r=commit]').textContent = big(m.commit);
      q('[data-r=best]').textContent = 'best case ' + big(m.bestCase);
    }
    function closeQuarter() {
      var won = fcOutcome(deals, qSeed()), m = fcModel(deals, cats, won);
      closed = true;
      Array.prototype.forEach.call(el.querySelectorAll('[data-fc]'), function (s) { s.disabled = true; });
      deals.forEach(function (d, i) {
        var p = q('[data-res="' + i + '"]');
        p.hidden = false;
        p.textContent = (won[i] ? 'Closed won' : 'Slipped') + ' · true chance was ' + pct(fcProb(d), 0) + (cats[i] === 'commit' && !won[i] ? ' · you committed it' : '');
      });
      q('[data-r=actual]').textContent = big(m.actual);
      q('[data-r=err]').textContent = 'commit was ' + pct(m.err, 0) + (m.commit >= m.actual ? ' over' : ' under');
      q('[data-act=close]').hidden = true; q('[data-act=next]').hidden = false;
      var ok = fcOk(m), v = q('[data-r=verdict]');
      v.className = 'lab-verdict ' + (ok ? 'ok' : '');
      if (ok) v.textContent = 'Called it: commit ' + big(m.commit) + ' against ' + big(m.actual) + ' closed. A commit you can trust is built from evidence: recent activity and a champion, not just the stage field.';
      else if (m.commit > m.actual) v.textContent = 'Over-called by ' + pct(m.err, 0) + ': ' + big(m.slippedCommit) + ' of committed deals slipped. Stale deals and deals with no champion slip, whatever their stage says.';
      else v.textContent = 'Under-called by ' + pct(m.err, 0) + '. Sandbagging hides real revenue and makes planning just as hard. Commit the fresh, championed late-stage deals.';
      if (quarter === 0 || !ok) v.textContent += ' (The expected value of this pipeline was ' + big(m.expected) + '.)';
      if (ok && !fired && done) { fired = true; done(100, JSON.stringify({ quarter: quarter + 1, commit: m.commit, actual: m.actual, err: Math.round(m.err * 100) })); }
    }
    function onChange(e) {
      var i = e.target.getAttribute && e.target.getAttribute('data-fc');
      if (i == null || closed) return;
      cats[+i] = e.target.value; totals();
    }
    function onClick(e) {
      var b = e.target.closest && e.target.closest('[data-act]');
      if (!b) return;
      if (b.getAttribute('data-act') === 'close' && !closed) closeQuarter();
      else if (b.getAttribute('data-act') === 'next') { quarter += 1; load(); }
    }
    el.addEventListener('change', onChange);
    el.addEventListener('click', onClick);
    load();
    return function () { el.removeEventListener('change', onChange); el.removeEventListener('click', onClick); };
  }

  var LABS = { funnel: labFunnel, tam: labTam, zopa: labZopa, unit: labUnit, forecast: labForecast };
  PX.lab = function (el, name, onDone) {
    var f = LABS[name];
    if (!el || !f) return function () {};
    return f(el, function (score, detail) { if (onDone) { try { onDone(score, detail); } catch (e) { console.error(e); } } }) || function () {};
  };
  PX.labTest = { FUN: FUN, funnelEff: funnelEff, funnelModel: funnelModel, funnelOk: funnelOk,
                 TAM: TAM, tamModel: tamModel, tamChecks: tamChecks, tamOk: tamOk,
                 ZP: ZP, zopaBuyer: zopaBuyer, zopaRound: zopaRound, zopaOk: zopaOk,
                 UNIT: UNIT, unitModel: unitModel, unitOk: unitOk,
                 FC: FC, fcPipeline: fcPipeline, fcProb: fcProb, fcOutcome: fcOutcome, fcGut: fcGut, fcRule: fcRule, fcModel: fcModel, fcOk: fcOk };
})();
