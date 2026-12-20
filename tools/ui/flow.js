/* The main user journeys, run inside the real app (Anvil App Server) by tools/ui_test.py through tools/live/drive.mjs.
   Resolves to {ok, log}. Keep log lines ASCII (the Windows console). Ported from the JavaScript version's
   tools/preview/tests/flowtest.html: landing, sign-up with the consent tick, dashboard, a module (read, drill all 10,
   challenge, module complete), review, programs, the locked examination, the Casebook filter, credentials, public
   verification + certificate, profile (job title + Honour Roll), feedback link, admin kept out, sign out, sign in. */
(async function () {
  const log = [], t0 = Date.now();
  const say = (m) => log.push(((Date.now() - t0) / 1000).toFixed(1) + 's ' + m);
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(fn, what, ms) {
    const end = Date.now() + (ms || 20000);
    while (Date.now() < end) { try { const v = fn(); if (v) return v; } catch (e) {} await sleep(150); }
    throw new Error('timed out waiting for: ' + what);
  }
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => Array.from(document.querySelectorAll(s));
  const vis = (el) => !!el && el.getClientRects().length > 0;
  const text = () => document.body.innerText;
  const byText = (sel, t) => $$(sel).find((e) => vis(e) && e.textContent.trim().replace(/\s+/g, ' ') === t);
  async function click(sel, t) {
    const el = await until(() => (t ? byText(sel, t) : $$(sel).find(vis)), sel + (t ? ' "' + t + '"' : ''));
    el.scrollIntoView({ block: 'center' });
    el.click();
    return el;
  }
  function type(input, value) {
    input.focus();
    input.value = value;
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.dispatchEvent(new Event('change', { bubbles: true }));
  }
  async function page(hash, ready, what) {
    if (location.hash !== hash) window.UI_READY = false;  // the old page stays until the router runs
    location.hash = hash;
    await until(() => window.UI_READY && location.hash === hash && ready(), what || hash, 40000);
    await sleep(300);
  }
  const ok = (cond, msg) => { if (!cond) throw new Error('FAILED: ' + msg); say('ok   ' + msg); };

  try {
    // ---- landing (visitors)
    await page('#landing', () => $('.lp-hero h1') && $$('.px-pcard').length >= 7, 'landing');
    ok($('.lp-hero a[href="#auth/signup"]'), 'landing: hero with a Start free link');
    await until(() => $$('.lp-hero .dbd-card').length === 8, 'deal board hero');
    await until(() => $('.lp-hero .dbd.done') && $$('.lp-hero .dbd-card.won').length === 5, 'deals reach Signed', 15000);
    ok($$('.dbd-lane[data-i="3"] .dbd-card').length === 5 && /\$650k/.test($('.dbd-total').textContent) && $('.lp-hero .dbd-card[href="#module/neg-prep"]'),
       'landing: the deal board moves five deals to Signed ($650k), each card links to its module');
    ok($('.lp-cert-img [data-cert] .holder') && $('.lp-cert-img [data-cert] .holder').textContent === 'Priya Raman', 'landing: the sample certificate is drawn');
    ok($$('.px-pcard').length === 8 && $$('.lp .px-case').length === 3 && $$('.lp .lb-card').length === 5, 'landing: 8 programs, 5 labs and 3 case files from the server');
    ok($('#watch .ytf-cover[data-yt-film="UXXuJFEhLfw"] img') && $('#watch .ytf-cover[data-yt-film="rRUgepAvXV4"] img') && !$('#watch iframe'), 'landing: Watch section with pitch + how-to on local covers, nothing loaded from YouTube before the press');
    ok($$('.lp-vs-row').length === 6 && $('[data-lk-open]'), 'landing: busy vs effective table and Privacy & Terms link');
    ok($$('.ui-nav a').map((a) => a.getAttribute('href')).join(',') === '#check,#tracks,#labs,#library,#cases', 'header: visitors get the Deal Sense Check, Programs, Labs, Library, Cases');

    // ---- members-only page sends visitors to sign in, then back
    await page('#credentials', () => true);
    await until(() => window.UI_READY && $$('.au-card input').length >= 2, 'redirected to sign in');
    ok(true, 'a members-only page asks visitors to sign in');

    // ---- sign up (needs the consent tick)
    await click('.au-card .ui-seg button', 'Create account');
    await until(() => $$('.au-card input').filter(vis).length >= 3, 'sign-up form');
    const inputs = $$('.au-card input[type=text], .au-card input[type=email], .au-card input[type=password]').filter(vis);
    type(inputs[0], 'Test Person'); type(inputs[1], 'flow' + Date.now() + '@example.com'); type(inputs[2], 'Hb-' + Math.random().toString(36).slice(2) + '-Kq7');
    await click('.anvil-role-btn-block button', 'Create account');
    await sleep(1200);
    ok(!$('.anvil-role-avatar button') || !vis($('.anvil-role-avatar button')), 'no account without the consent tick');
    const tick = $('.au-card input[type=checkbox]');
    ok(tick, 'the consent tick box is there');
    if (!tick.checked) tick.click();
    await click('.anvil-role-btn-block button', 'Create account');
    await until(() => location.hash === '#credentials' && window.UI_READY && $('.anvil-role-cr-path'), 'back on the page they wanted', 40000);
    ok(/No credentials yet/.test(text()), 'sign-up: signed in, sent on to Credentials (empty state + Certified Dealmaker path)');
    ok($('.anvil-role-avatar button') && /TP/.test($('.anvil-role-avatar button').textContent), 'header: account button with initials');

    // ---- dashboard
    await page('#home', () => $$('.hm-track').length >= 7, 'home');
    ok(/Test/.test($('.hm-top h1').textContent), 'dashboard greets the new member by first name');
    ok($$('.hm-track').length === 8, 'dashboard lists the 8 programs');
    ok($('.hm-next a[href="#module/core-toolkit"]'), 'dashboard suggests the first module');
    ok($$('.ui-nav a').length === 6 && $$('.anvil-role-hm-week .wd').length === 7, 'members get 6 header links; the week strip has 7 days');
    ok(vis($('.hm-noplan')) && !vis($('.hm-plan')), 'dashboard invites a new member to make a plan');

    // ---- module: read the briefing, then drill
    await page('#module/core-toolkit', () => $$('.px-para').length && $$('.px-src').length >= 2, 'module');
    ok($$('.md .px-case').length >= 1 && $$('.px-dd-li').length >= 4, 'module shows the briefing, Do / Avoid, case files and sources');
    ok(!vis($('.md-lab')) && $$('.md .lib-row').length >= 3, 'a module without a lab hides the lab card and lists further reading');
    await click('.md-read .anvil-role-btn button', 'Mark as read and drill');
    await until(() => location.hash === '#study/core-toolkit' && window.UI_READY && vis($('.px-card')), 'drill opens', 30000);
    ok(true, 'marking the briefing read opens the drill');
    let rated = 0;
    for (let k = 0; k < 40 && !vis($('.st-done')); k++) {
      const rv = $('.px-card .anvil-role-btn-lg button');
      if (vis(rv)) { rv.click(); await until(() => vis($('.anvil-role-px-rate-yes button')), 'revealed'); }
      const yes = $('.anvil-role-px-rate-yes button');
      if (!vis(yes)) break;
      const before = $('.px-drill .count').textContent;
      yes.click(); rated++;
      await until(() => vis($('.st-done')) || ($('.px-drill .count').textContent !== before && vis($('.px-card .anvil-role-btn-lg button'))), 'next card', 15000);
    }
    await until(() => vis($('.st-done')), 'session summary');
    ok(rated === 9, 'drilled all 9 items of the module (' + rated + ')');
    ok(/100%/.test($('.st-done').textContent), 'session summary shows the score');

    // ---- keyboard: Space reveals, 2 rates (a second module, one card)
    await page('#study/core-icp', () => vis($('.px-card')), 'second drill');
    document.dispatchEvent(new KeyboardEvent('keydown', { key: ' ', bubbles: true }));
    await until(() => vis($('.anvil-role-px-rate-yes button')), 'space reveals');
    const c1 = $('.px-drill .count').textContent;
    document.dispatchEvent(new KeyboardEvent('keydown', { key: '2', bubbles: true }));
    await until(() => $('.px-drill .count').textContent !== c1, 'key 2 rates');
    ok(true, 'drill keys: Space reveals, 2 says Got it');

    // ---- challenge: write, compare, tick the rubric, pass, module complete
    await page('#challenge/ch-core-toolkit', () => vis($('.ch-form textarea')), 'challenge');
    ok($('.ch-form') && text().length > 600, 'challenge page shows the scenario');
    type($('.ch-form textarea'), 'Start with the ten best current customers, find what they share, write the ICP in one line, rebuild the pipeline stages with exit criteria, and work the target back to weekly activity.');
    await click('.ch-form .anvil-role-btn button', 'Submit and compare');
    await until(() => vis($('.ch-model')) && $$('.px-rub input').length >= 4, 'model answer');
    ok(/model answer/.test($('.ch-model').textContent), 'submitting shows the model answer and the rubric');
    $$('.px-rub input').forEach((b) => b.click());
    ok($$('.px-rub.on').length === $$('.px-rub').length, 'ticked criteria turn green');
    await click('.ch-model .anvil-role-btn button', 'Record my score');
    await until(() => vis($('.ch-result')), 'challenge result', 30000);
    ok($('.ch-result.pass') && /100%/.test($('.ch-result').textContent), 'challenge passed at 100%');
    ok(/Module complete/.test($('.ch-result').textContent), 'briefing + drills + challenge completes the module');
    ok($$('.px-rub input').every((b) => b.disabled), 'the rubric is locked once the score is recorded');
    await page('#home', () => $('.hm-next a[href]'), 'home again');
    ok($('.hm-next a[href="#module/core-icp"]'), 'dashboard moves on to module 2');

    // ---- review, programs, examination, casebook
    await page('#study/review', () => vis($('.ui-empty')) || vis($('.px-card')), 'review');
    ok(/Nothing due/.test(text()), 'nothing due right after learning');
    await page('#tracks', () => $$('.px-pcard').length >= 7, 'programs');
    ok($$('.px-pcard').length === 8 && $('.tr-fellow'), 'programs catalogue shows 8 programs and Certified Dealmaker');
    await page('#tracks/core', () => $$('.tr-mod').length >= 5, 'one program');
    ok($$('.tr-mod').length === 5 && /Complete/.test($('.tr-mods').textContent), 'program page lists 4 modules + the examination, with progress');
    await page('#exam/core', () => $$('.ex-paper').some(vis), 'examination');
    ok(/complete every module first/i.test(text()) && $$('.px-mlink').filter(vis).length === 3, 'examination is locked until every module is complete (3 to go)');
    await page('#cases', () => $$('.px-case').length >= 20, 'case files');
    const nCases = $$('.px-case').length;
    await click('.cb-filter .anvil-role-seg button', 'Cautionary');
    await until(() => $$('.px-case').length < nCases, 'filtered');
    ok($$('.px-case.cautionary').length === $$('.px-case').length, 'case files are listed and filter by kind');
    await page('#cases/disneypixar', () => $$('.px-para').length && $('.cb-lesson'), 'one case file');
    ok($$('.px-src').length >= 1 && $$('.cb-nav a').some(vis), 'a case file: story, lesson, sources, previous / next');


    // ---- the Library: filter, search, save to the reading list
    await page('#library', () => $$('.lib-row').length >= 60, 'library');
    const nRes = $$('.lib-row').length;
    type($('.lib-search input'), 'negotiation');
    await until(() => $$('.lib-row').length < nRes && $$('.lib-row').length >= 1, 'search narrows');
    ok(true, 'library: search narrows the list (' + $$('.lib-row').length + ')');
    type($('.lib-search input'), '');
    await until(() => $$('.lib-row').length === nRes, 'search cleared');
    const save = await until(() => $$('.lib-row .anvil-role-btn button').find(vis), 'a save button');
    save.click();
    await until(() => $$('.lib-row .anvil-role-btn button').some((b) => b.textContent.trim() === 'Saved'), 'saved');
    $$('.lib-checks input[type=checkbox]').filter(vis)[1].click();
    await until(() => $$('.lib-row').length === 1, 'reading list filter');
    ok(true, 'library: Save puts a resource on the reading list');

    // ---- labs: list, then reach the unit economics goal; the others render and react
    await page('#labs', () => $$('.lb-card').length === 5, 'labs');
    ok(true, 'labs: five labs listed');
    const setK = (root, k, v) => { const r = $(root + ' input[data-k=' + k + ']'); r.value = String(v); r.dispatchEvent(new Event('input', { bubbles: true })); };
    await page('#labs/unit', () => $('.lab-unit [data-r=ratio]') && $('.lab-unit [data-r=ratio]').textContent, 'unit lab');
    ok(!$('.lab-unit .lab-verdict.ok'), 'unit lab: the starting numbers miss the goal (' + $('.lab-unit [data-r=ratio]').textContent + ')');
    setK('.lab-unit', 'n', 25); setK('.lab-unit', 'arpa', 250); setK('.lab-unit', 'gm', 75); setK('.lab-unit', 'churn', 2);
    await until(() => $('.lab-unit .lab-verdict.ok'), 'unit economics pass');
    await until(() => vis($('.anvil-role-badge-good')) || /Completed/.test(text()), 'lab recorded', 20000);
    ok(true, 'unit lab: better retention and margin reach LTV:CAC 3+ and 12-month payback; the run is recorded');
    await page('#labs/funnel', () => $('.lab-fun [data-r=need]') && $('.lab-fun [data-r=need]').textContent, 'funnel lab');
    ok(!$('.lab-fun .lab-verdict.ok'), 'funnel lab: the starting plan does not add up');
    await page('#labs/tam', () => $('.lab-tam [data-r=som]') && $('.lab-tam [data-r=som]').textContent, 'market sizer');
    ok(!$('.lab-tam .lab-verdict.ok'), 'market sizer: the starting assumptions fail the sanity checks');
    await page('#labs/zopa', () => $('.lab-zopa [data-act=run]'), 'negotiation round');
    ok(/walk-away/i.test($('.lab-zopa').textContent), 'negotiation round renders its controls');
    await page('#labs/forecast', () => $$('.lab-fc select').length >= 10, 'call the quarter');
    ok($$('.lab-fc select').length === 12, 'call the quarter: twelve deals to categorise');

    // ---- Deal Sense Check (public) and the Pitch Clinic
    await page('#check', () => vis($('.ck-intro')) || $$('button').some((b) => /Start/.test(b.textContent) && vis(b)), 'deal sense check');
    ok(true, 'Deal Sense Check intro renders');
    await page('#studio', () => $$('.sd-brief-card').length === 3, 'clinic');
    ok(true, 'Pitch Clinic: three practice briefs');
    await page('#studio/practice/warehouse', () => vis($('.sd-mark')) && $('.sd-stamp b') && $('.sd-stamp b').textContent, 'practice brief');
    ok($('.sd-stamp b').textContent === 'D', 'the hurried cold email grades D (' + $('.sd-stamp b').textContent + ')');
    ok($$('.sd-notes > div, .anvil-role-sd-notes > div > *').length >= 3, 'margin notes listed');

    // ---- study plan
    await page('#plan', () => vis($('.pl-form')), 'plan');
    ok(vis($('.pl-main .ui-empty')), 'plan: empty state before the first plan');
    await click('.pl-form .anvil-role-btn-primary button', 'Build my plan');
    await until(() => $$('.pl-week').length >= 4, 'weeks appear', 30000);
    ok($('.pl-week.current') && $$('.px-step.done').length >= 1, 'plan: weeks with dates, this week marked, finished modules ticked');
    await page('#home', () => vis($('.hm-plan')), 'home with a plan');
    ok($$('.hm-plan .px-step').length >= 1, 'dashboard shows this week of the plan');

    // ---- public verification + certificate of a demo credential
    await page('#verify/DLC-NEG-2026-T4WX9N', () => vis($('.vf-res')), 'verify');
    ok($('.vf-res.ok') && /Priya Raman/.test($('.vf-res').textContent), 'a demo credential verifies');
    await page('#certificate/DLC-NEG-2026-T4WX9N', () => $('[data-cert] .holder'), 'certificate');
    ok($('[data-cert] .holder').textContent === 'Priya Raman' && /Valid credential/.test(text()), 'certificate page renders the holder and says it is valid');
    ok(!vis($('.ce-top a[href*="linkedin"]')), 'Add to LinkedIn is only for the holder');
    await page('#certificate/DLC-CDM-2026-D9RV3C', () => $('[data-cert].arch'), 'architect certificate');
    ok(true, 'the Certified Dealmaker certificate is the dark version');
    await page('#verify/NOPE-123', () => vis($('.vf-res')), 'verify unknown');
    ok($('.vf-res.bad') && /Not found/.test($('.vf-res').textContent), 'an unknown code is reported as not found');
    type($('.vf-form input'), 'dlc-neg-2026-t4wx9n');
    await click('.vf-form .anvil-role-btn button', 'Verify');
    await until(() => $('.vf-res.ok'), 'lookup');
    ok(location.hash === '#verify/DLC-NEG-2026-T4WX9N', 'a lookup puts the code in the address (shareable)');

    // ---- profile: job title + Honour Roll opt-in
    await page('#profile', () => $('.pf-grid'), 'profile');
    const pfInputs = $$('.pf-grid input').filter((i) => vis(i) && i.type !== 'checkbox');
    type(pfInputs[1], 'Head of Partnerships');
    const hb = $('.pf-grid input[type=checkbox]');
    if (!hb.checked) hb.click();
    await click('.pf-grid .anvil-role-btn-primary button', 'Save');
    await sleep(2500);
    await page('#credentials', () => $('.anvil-role-px-check input'), 'credentials again');
    ok($('.anvil-role-px-check input').checked, 'profile saves the Honour Roll choice (credentials page agrees)');
    await page('#profile', () => $('.pf-grid'), 'profile again');
    ok($$('.pf-grid input').filter((i) => vis(i) && i.type !== 'checkbox')[1].value === 'Head of Partnerships', 'profile saves the job title');

    // ---- feedback: one footer link, and it goes to Prepsto
    const pl = $$('.ui-footer [data-prepsto-open]');
    ok(pl.length === 1 && pl[0].textContent.trim() === 'Submit feedback' && /prepsto\.com\/#f\//.test(pl[0].href), 'the footer has one Submit feedback link to Prepsto');
    ok(/arkvital\.com/.test($('.ui-footer').textContent) && /addanapp\.com/.test($('.ui-footer').textContent), 'footer: Contact developer + Parent company');

    // ---- members can't open admin
    await page('#admin', () => true);
    await sleep(800);
    ok(!$('.ad-stats'), 'non-admins are kept out of #admin');

    // ---- light / dark switch in the account menu
    await click('.anvil-role-avatar button');
    await click('.ui-menu .ui-seg button', 'Dark');
    ok(document.documentElement.classList.contains('ui-dark'), 'menu: Dark switches the theme');
    await click('.ui-menu .ui-seg button', 'Auto');

    // ---- sign out
    await click('.ui-menu button', 'Sign out');
    await until(() => location.hash === '#landing' && window.UI_READY && $('.ui-header .ui-btn.primary'), 'signed out');
    ok(true, 'sign out: back to the landing page as a visitor');

    // ---- sign in with a wrong password
    await page('#auth', () => $$('.au-card input').filter(vis).length >= 2, 'sign in');
    const li = $$('.au-card input[type=email], .au-card input[type=password]').filter(vis);
    type(li[0], 'nobody@example.com'); type(li[1], 'wrong-password-123');
    await click('.anvil-role-btn-block button', 'Sign in');
    await until(() => vis($('.anvil-role-msg-error')), 'error message');
    ok(true, 'a wrong password shows an error');

    say('PASSED');
    return { ok: true, log: log };
  } catch (e) {
    say(String(e && e.message || e));
    return { ok: false, log: log };
  }
})();
