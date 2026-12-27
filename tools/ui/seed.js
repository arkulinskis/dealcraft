/* For screenshots of member pages: sign up a fresh account and add one item. Resolves to window.SEED.
   Extend it so every member page has something to show (the app's own main objects). */
(async function () {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(fn, what, ms) {
    const end = Date.now() + (ms || 30000);
    while (Date.now() < end) { try { const v = fn(); if (v) return v; } catch (e) {} await sleep(150); }
    throw new Error('timed out waiting for: ' + what);
  }
  const $ = (s) => document.querySelector(s), $$ = (s) => Array.from(document.querySelectorAll(s));
  function type(input, value) {
    input.focus(); input.value = value;
    input.dispatchEvent(new Event('input', { bubbles: true })); input.dispatchEvent(new Event('change', { bubbles: true }));
  }
  try {
    if (location.hash !== '#auth/signup') window.UI_READY = false;
    location.hash = '#auth/signup';
    await until(() => window.UI_READY && $$('.au-card input').length >= 3, 'sign-up');
    const inputs = $$('.au-card input[type=text], .au-card input[type=email], .au-card input[type=password]');
    type(inputs[0], 'Alexandria Montgomery-Okonkwo Vandersteenhuyzen'); type(inputs[1], 'shots' + Date.now() + Math.random().toString(36).slice(2, 7) + '@example.com'); type(inputs[2], 'Hb-' + Math.random().toString(36).slice(2) + '-Kq7');
    const tick = $('.au-card input[type=checkbox]'); if (tick && !tick.checked) tick.click();
    $$('.anvil-role-btn-block button').find((b) => /Create account/.test(b.textContent)).click();
    await until(() => location.hash === '#home' && window.UI_READY, 'home', 60000);
    // worst-case data: a very long name (above), a plan, one module briefing read
    window.UI_READY = false; location.hash = '#plan';
    await until(() => window.UI_READY && $$('.pl-form .anvil-role-btn-primary button').length, 'plan page');
    $('.pl-form .anvil-role-btn-primary button').click();
    await until(() => $$('.pl-week').length >= 3, 'plan built', 30000);
    window.UI_READY = false; location.hash = '#module/core-toolkit';
    await until(() => window.UI_READY && $$('.md-steps .anvil-role-btn button').length, 'module');
    $('.md-steps .anvil-role-btn button').click();
    await sleep(2500);
    // one finished deal at the Deal Table (two questions, an offer, signed) and a second one still open
    const see = (e) => e && e.getClientRects().length, btn = (t) => $$('.dcn .anvil-role-btn button').find((b) => see(b) && !b.disabled && b.textContent.trim().indexOf(t) === 0);
    const moves = () => ($('.dcn-bar .mv') || {}).textContent;
    async function step(el, what) { const was = moves(); el.click(); await until(() => moves() !== was || see($('.dcn-verdict')) || see($('.dcn-nib')), what); await sleep(300); }
    for (const id of ['roastery', 'agency']) {
      window.UI_READY = false; location.hash = '#table/' + id;
      (await until(() => window.UI_READY && btn('Sit down'), 'briefing ' + id)).click();
      await until(() => btn('Offer this package'), 'at the table ' + id);
      for (let i = 0; i < 2; i++) await step($$('.dcn-ask .q').find((b) => see(b) && !b.disabled), 'answer');
      await step(btn('Offer this package'), 'their answer');
      if (id === 'agency') break;
      btn('Sign their offer').click();
      let last = 0;   // the question before a bad deal and the last request come when they come: answer each as soon as it shows
      await until(() => {
        if (see($('.dcn-verdict'))) return true;
        const b = $$('.modal button').find((x) => see(x) && /Sign it/.test(x.textContent)) || btn('Keep the deal');
        if (b && Date.now() - last > 3000) { last = Date.now(); b.click(); }
      }, 'cards', 60000);
    }
    // two real deals on the desk: one with a next step, one without
    window.UI_READY = false; location.hash = '#desk';
    await until(() => window.UI_READY && see($('.dsk-add')), 'desk');
    for (const d of [['Larch Court Hotel and Conference Centre', 'Fresh bread every morning, seven days a week', '6,700'], ['Quill and Co', 'A new website', '9500']]) {
      const n = $$('.dsk-row').length, f = $$('.dsk-add input');
      f.forEach((x, i) => type(x, d[i]));
      $('.dsk-add .anvil-role-btn button').click();
      await until(() => $$('.dsk-row').length === n + 1, 'deal added');
    }
    const row = $$('.dsk-row').find((x) => /Larch/.test(x.textContent)), deal = row.querySelector('a.nm').getAttribute('href').split('/')[1], box = row.querySelector('.nx input');
    type(box, 'Ask Marta if the proposal arrived'); box.dispatchEvent(new FocusEvent('blur')); box.blur();   // headless Chrome sends no blur by itself
    await sleep(1500);
    $$('.dsk-low .anvil-role-btn-primary button')[0].click();
    await until(() => $$('.dsk-hour').length === 8, 'the selling hour');
    window.UI_READY = false; location.hash = '#home';
    await until(() => window.UI_READY && $('.hm-top h1'), 'home again');
    window.SEED = { home: '#home', deskdeal: '#deal/' + deal + '/deal', deskprop: '#deal/' + deal + '/proposal', deskfollow: '#deal/' + deal + '/follow', dealdone: '#table/roastery', dealplay: '#table/agency', deals: '#table' };
    return window.SEED;
  } catch (e) {
    return { error: String(e && e.message || e) };
  }
})();
