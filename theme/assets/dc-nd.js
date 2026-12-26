/* dc-nd.js: the Deal Table in 3D and the chart of a finished negotiation. Loads after nd-stage.js (three.js on demand).

   DC.table(el, dataJson, onPick)  -> {set(dataJson), destroy()}
     Every term of a deal is a rail across the table, from their end (far) to yours (near). A piece stands on the option that
     is on offer. Next to every option: a teal column = what it is worth to you, a brass column = what it is worth to them.
     A face-down card = nobody has told you yet. All heights are the deal's own dollars, on one scale.
     data = {terms: [{name, mine: [dollars], them: [dollars] | null, rough: {size 1-3, steps [0-3, -1 = impossible]} | null, at: option,
             better: option | null}], signed: bool, locked: bool}
     onPick(term index, option index) after a click on an option (the page offers the same with buttons)
   DC.dance(el, debriefJson)       the offers as points: across = worth to them, up = worth to you, with the best possible edge
   DC.solve(termsJson, walk, limit) for "Your own deal" (nothing leaves the browser): goes through every package and returns JSON
     {count, zone, best_joint, fair, mine, options: [three packages worth the same to them], you/them per package} */
(function () {
  'use strict';
  var DC = window.DC = window.DC || {};
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function money(n) { return (n < 0 ? '-$' : '$') + Math.abs(Math.round(n)).toLocaleString('en-US'); }

  /* ---------------------------------------------------------------- shapes, light, camera */
  function kit(ctx) {
    var T = ctx.THREE;
    function rbox(w, h, d, r, bev) {        // rounded corners and a soft bevel, standing on y = 0
      r = Math.min(r, w / 2 - 0.01, d / 2 - 0.01); var b = Math.min(bev == null ? 0.04 : bev, h / 3, r / 1.5), W = w / 2 - b, D = d / 2 - b, q = Math.max(0.01, r - b);
      var s = new T.Shape(); s.moveTo(-W + q, -D); s.lineTo(W - q, -D); s.quadraticCurveTo(W, -D, W, -D + q); s.lineTo(W, D - q); s.quadraticCurveTo(W, D, W - q, D);
      s.lineTo(-W + q, D); s.quadraticCurveTo(-W, D, -W, D - q); s.lineTo(-W, -D + q); s.quadraticCurveTo(-W, -D, -W + q, -D);
      var g = new T.ExtrudeGeometry(s, { depth: Math.max(0.005, h - 2 * b), bevelEnabled: true, bevelSize: b, bevelThickness: b, bevelSegments: 3, curveSegments: 7 });
      g.rotateX(-Math.PI / 2); g.translate(0, b, 0); return g;
    }
    function fit(dir, pts, pad) {           // the nearest camera along dir that keeps every point in view, then centred
      var cam = ctx.camera, c = new T.Vector3(), d = new T.Vector3().fromArray(dir).normalize(), v = new T.Vector3(), lo, hi, e;
      new T.Box3().setFromPoints(pts).getCenter(c);
      function at(m) { cam.position.copy(c).addScaledVector(d, m); cam.lookAt(c); cam.updateMatrixWorld(); cam.updateProjectionMatrix(); }
      function edges() { var x = [9, -9, 9, -9]; pts.forEach(function (p) { v.copy(p).project(cam); x[0] = Math.min(x[0], v.x); x[1] = Math.max(x[1], v.x); x[2] = Math.min(x[2], v.y); x[3] = Math.max(x[3], v.y); }); return x; }
      for (var turn = 0; turn < 4; turn++) {
        lo = 4; hi = 90;
        for (var i = 0; i < 20; i++) { var mid = (lo + hi) / 2; at(mid); e = edges(); if (e[1] - e[0] < 2 * pad[0] && e[3] - e[2] < 2 * pad[1]) hi = mid; else lo = mid; }
        at(hi); e = edges();
        var half = Math.tan(cam.fov * Math.PI / 360) * hi, right = new T.Vector3().setFromMatrixColumn(cam.matrixWorld, 0), up = new T.Vector3().setFromMatrixColumn(cam.matrixWorld, 1);
        c.addScaledVector(right, (e[0] + e[1]) / 2 * half * cam.aspect).addScaledVector(up, (e[2] + e[3]) / 2 * half); at(hi);
      }
    }
    return { rbox: rbox, fit: fit };
  }

  var LEN = 6.6, GAP = 1.86, TOP = 0.5;
  function stopZ(i, n) { return n < 2 ? 0 : -LEN / 2 + LEN * i / (n - 1); }

  function scale(d) {                       // dollars -> column height, one scale for the whole table
    var m = 1;
    d.terms.forEach(function (t) {
      var a = t.mine.slice(), lo = Math.min.apply(null, a); a.forEach(function (x) { m = Math.max(m, x - lo); });
      if (t.them) { var b = t.them.filter(function (x) { return x > -20000; }), l2 = Math.min.apply(null, b); b.forEach(function (x) { m = Math.max(m, x - l2); }); }
    });
    return m;
  }
  function heights(d) {                     // per term and option: [your height, their height or null (unknown) or -1 (impossible)]
    var m = scale(d), H = 2.0;
    return d.terms.map(function (t) {
      var lo = Math.min.apply(null, t.mine), b = t.them ? t.them.filter(function (x) { return x > -20000; }) : null, l2 = b ? Math.min.apply(null, b) : 0;
      return t.mine.map(function (x, i) {
        var h = null;
        if (t.them) h = t.them[i] <= -20000 ? -1 : (t.them[i] - l2) / m * H;
        else if (t.rough) h = t.rough.steps[i] < 0 ? -1 : t.rough.steps[i] / 3 * [0, 0.35, 0.75, 1.25][t.rough.size];
        return [(x - lo) / m * H, h];
      });
    });
  }

  /* the picture without WebGL: the same rails, pieces and columns, from above */
  function still(d) {
    var n = d.terms.length, w = 640, h = 330, hs = heights(d), out = '<svg viewBox="0 0 640 330" width="100%" height="100%" preserveAspectRatio="xMidYMid meet" aria-hidden="true">' +
      '<rect x="14" y="18" width="612" height="294" rx="22" fill="var(--c-surface-2)" stroke="var(--c-accent)" stroke-width="2"/>';
    d.terms.forEach(function (t, k) {
      var x = 14 + 612 * (k + 0.5) / n, N = t.mine.length;
      out += '<line x1="' + x + '" y1="46" x2="' + x + '" y2="284" stroke="var(--fig-line)" stroke-width="5" stroke-linecap="round"/>';
      for (var i = 0; i < N; i++) {
        var y = 46 + 238 * i / (N - 1), a = hs[k][i];
        out += '<rect x="' + (x - 12 - a[0] * 14) + '" y="' + (y - 5) + '" width="' + (a[0] * 14 + 1) + '" height="10" rx="2" fill="var(--c-brand)" opacity="' + (i === t.at ? 1 : 0.35) + '"/>';
        if (a[1] != null && a[1] >= 0) out += '<rect x="' + (x + 11) + '" y="' + (y - 5) + '" width="' + (a[1] * 14 + 1) + '" height="10" rx="2" fill="var(--c-accent)" opacity="' + (i === t.at ? 1 : 0.35) + '"/>';
      }
      out += '<circle cx="' + x + '" cy="' + (46 + 238 * t.at / Math.max(1, N - 1)) + '" r="10" fill="var(--c-ink)" stroke="var(--c-accent)" stroke-width="3"/>';
    });
    return out + '</svg>';
  }

  DC.table = function (el, json, onPick) {
    var d = JSON.parse(json), dead = false, api = null, shape = '';
    el.classList.add('dcn-stage');
    el.innerHTML = '<div class="nd-still" data-r="still"></div><div class="dcn-tags" data-r="tags" aria-hidden="true"></div>' +
      '<span class="dcn-end them" data-r="far" aria-hidden="true">Their end</span><span class="dcn-end me" data-r="near" aria-hidden="true">Your end</span>';
    var q = function (r) { return el.querySelector('[data-r=' + r + ']'); }, tags = q('tags');
    function key(x) { return x.terms.map(function (t) { return t.name + t.mine.length; }).join('|'); }
    function names() { tags.innerHTML = d.terms.map(function (t) { return '<span class="dcn-tag">' + esc(t.name) + '</span>'; }).join(''); }
    function mount() {
      shape = key(d); names(); q('still').innerHTML = still(d); api = null;
      if (window.ND) window.ND.stage(el, { fov: 30, camera: [0, 12, 12], look: [0, 0, 0], build: function (ctx) { api = build(ctx, el, tags, function () { return d; }, onPick); return api; } });
    }
    mount();
    return {
      set: function (j) {
        if (dead) return;
        d = JSON.parse(j); q('still').innerHTML = still(d);
        if (key(d) !== shape) { if (el.__nd) el.__nd.dispose(); el.classList.remove('nd-on'); mount(); return; }
        if (api) { api.change(); if (el.__nd) el.__nd.redraw(); }
      },
      destroy: function () { dead = true; if (el.__nd) el.__nd.dispose(); el.innerHTML = ''; }
    };
  };

  function build(ctx, el, tags, get, onPick) {
    var T = ctx.THREE, k = kit(ctx), scene = ctx.scene, n = get().terms.length, W = n * GAP + 0.7, D = LEN + 2.0, mats = [];
    function mat(token, fallback, o) { var m = new T.MeshStandardMaterial(Object.assign({ roughness: 0.55, metalness: 0.02 }, o || {})); mats.push([m, token, fallback]); return m; }
    function mesh(geo, m, x, y, z, parent) { var o = new T.Mesh(geo, m); o.position.set(x || 0, y || 0, z || 0); o.castShadow = o.receiveShadow = true; (parent || scene).add(o); return o; }
    /* light: a warm key from the left, a cool rim behind, soft fill */
    ctx.renderer.shadowMap.enabled = true; ctx.renderer.shadowMap.type = T.PCFSoftShadowMap;
    var hemi = new T.HemisphereLight(0xffffff, 0xaebfc0, 1.7), sun = new T.DirectionalLight(0xfff2df, 2.5), rim = new T.DirectionalLight(0xcfeeff, 0.8);
    sun.position.set(-4, 14, 4); rim.position.set(7, 6, -9); sun.castShadow = true;
    sun.shadow.mapSize.set(ctx.small ? 1024 : 2048, ctx.small ? 1024 : 2048); sun.shadow.radius = 5; sun.shadow.bias = -0.0005; sun.shadow.normalBias = 0.03;
    var sc = sun.shadow.camera; sc.left = sc.bottom = -9; sc.right = sc.top = 9; sc.near = 1; sc.far = 36;
    var floor = new T.Mesh(new T.PlaneGeometry(80, 80), new T.ShadowMaterial({ opacity: 0.11 })); floor.rotation.x = -Math.PI / 2; floor.position.y = -0.7; floor.receiveShadow = true;
    scene.add(hemi, sun, rim, floor);
    /* the table: a dark body on a foot, a brass inlay, a light writing surface */
    var body = mat('--dcn-body', '#17383b', { roughness: 0.42 }), brass = mat('--c-accent', '#b8741a', { roughness: 0.3, metalness: 0.55 }), top = mat('--dcn-top', '#e9f0ef', { roughness: 0.8 }), groove = mat('--dcn-groove', '#c3d2d1', { roughness: 0.9 });
    mesh(k.rbox(W, 0.42, D, 0.85, 0.12), body, 0, 0, 0); mesh(k.rbox(W - 0.34, 0.05, D - 0.34, 0.7, 0.015), brass, 0, 0.4, 0); mesh(k.rbox(W - 0.46, 0.07, D - 0.46, 0.64, 0.02), top, 0, 0.41, 0);
    mesh(k.rbox(W * 0.42, 1.3, D * 0.3, 0.5, 0.08), body, 0, -1.32, 0); mesh(k.rbox(W * 0.62, 0.22, D * 0.48, 0.6, 0.08), body, 0, -1.58, 0);
    var X = get().terms.map(function (_t, i) { return (i - (n - 1) / 2) * GAP; });
    X.forEach(function (x) { mesh(k.rbox(0.2, 0.05, LEN + 0.5, 0.1, 0.015), groove, x, TOP - 0.03, 0); });
    /* one set of instances per kind of thing, so the whole table stays under twenty draw calls */
    var stops = []; get().terms.forEach(function (t, a) { t.mine.forEach(function (_m, i) { stops.push({ t: a, i: i, z: stopZ(i, t.mine.length), mine: 0, them: 0, card: 1 }); }); });
    var plain = function (o) { return new T.MeshStandardMaterial(Object.assign({ color: 0xffffff, roughness: 0.5 }, o || {})); };
    function many(geo, m) { var x = new T.InstancedMesh(geo, m, stops.length); x.castShadow = x.receiveShadow = true; x.frustumCulled = false; scene.add(x); return x; }
    var colGeo = k.rbox(0.4, 1, 0.4, 0.1, 0.035), mineI = many(colGeo, plain({ roughness: 0.45 })), themI = many(colGeo, plain({ roughness: 0.36, metalness: 0.3 })), cardI = many(k.rbox(0.44, 0.045, 0.44, 0.08, 0.012), plain({ roughness: 0.85 }));
    var hit = new T.BoxGeometry(1.7, 1.2, 0.8);
    stops.forEach(function (s) { var o = new T.Mesh(hit, body); o.visible = false; o.position.set(X[s.t], 0.9, s.z); o.userData.stop = s; scene.add(o); ctx.pickables.push(o); });
    /* the pieces: a turned knob with a brass collar */
    var prof = [[0, 0], [0.36, 0], [0.4, 0.05], [0.4, 0.13], [0.33, 0.2], [0.17, 0.3], [0.14, 0.5], [0.2, 0.62], [0.27, 0.74], [0.27, 0.86], [0.18, 0.98], [0, 1.02]].map(function (p) { return new T.Vector2(p[0], p[1]); });
    var knob = new T.LatheGeometry(new T.SplineCurve(prof).getPoints(40), 36), ink = mat('--dcn-piece', '#0d2326', { roughness: 0.28 }), collar = new T.TorusGeometry(0.165, 0.045, 12, 32);
    var pieces = X.map(function (x) { var g = new T.Group(); g.position.set(x, TOP, 0); scene.add(g); mesh(knob, ink, 0, 0, 0, g); var c = mesh(collar, brass, 0, 0.42, 0, g); c.rotation.x = Math.PI / 2; return g; });
    var ring = new T.TorusGeometry(0.46, 0.05, 12, 40), rings = X.map(function (x) { var r = mesh(ring, brass, x, TOP + 0.05, 0); r.rotation.x = Math.PI / 2; r.visible = false; return r; });
    /* the seal that lands when the deal is signed */
    var seal = new T.Group(); seal.position.set(W / 2 - 0.75, TOP, D / 2 - 0.62); scene.add(seal);
    mesh(new T.CylinderGeometry(0.36, 0.4, 0.13, 40), brass, 0, 0.07, 0, seal); [0, 1, 2].forEach(function (i) { mesh(k.rbox(0.4 - i * 0.12, 0.04, 0.07, 0.03, 0.01), ink, 0, 0.13, -0.13 + i * 0.13, seal); });
    seal.visible = false; var drop = 0;

    var M = new T.Matrix4(), col = {}, want = null, dark = false;
    function tint() {
      mats.forEach(function (m) { m[0].color.copy(ctx.color(m[1], m[2])); });
      var bg = ctx.color('--c-bg', '#fff'); dark = bg.r + bg.g + bg.b < 1;
      hemi.intensity = dark ? 1.15 : 1.7; sun.intensity = dark ? 2.1 : 2.5; floor.material.opacity = dark ? 0.4 : 0.14;
      var ground = ctx.color('--dcn-top', '#e9f0ef');
      col = { mine: ctx.color('--c-brand', '#0b6e6e'), them: ctx.color('--c-accent', '#b8741a'), card: ctx.color('--dcn-card', '#8fa6a7'), no: ctx.color('--c-bad', '#b42318') };
      col.mineFar = col.mine.clone().lerp(ground, 0.55); col.themFar = col.them.clone().lerp(ground, 0.55);
    }
    function change() {
      want = heights(get());
      get().terms.forEach(function (t, i) { rings[i].visible = t.better != null && t.better !== t.at; if (t.better != null) rings[i].position.z = stopZ(t.better, t.mine.length); });
      if (get().signed && !seal.visible) { seal.visible = true; drop = ctx.still ? 0 : 1; } if (!get().signed) seal.visible = false;
    }
    function ease(a, b, dt) { return dt ? a + (b - a) * Math.min(1, dt * 7) : b; }
    function settle(dt) {
      var d = get();
      stops.forEach(function (s, j) {
        var h = want[s.t][s.i], on = d.terms[s.t].at === s.i, x = X[s.t];
        s.mine = ease(s.mine, Math.max(0.045, h[0]), dt); s.them = ease(s.them, h[1] == null || h[1] < 0 ? 0.001 : Math.max(0.045, h[1]), dt); s.card = ease(s.card, h[1] == null ? 1 : h[1] < 0 ? 1 : 0.001, dt);
        M.makeScale(1, s.mine, 1); M.setPosition(x - 0.56, TOP, s.z); mineI.setMatrixAt(j, M); mineI.setColorAt(j, on ? col.mine : col.mineFar);
        M.makeScale(1, s.them, 1); M.setPosition(x + 0.56, TOP, s.z); themI.setMatrixAt(j, M); themI.setColorAt(j, on ? col.them : col.themFar);
        M.makeScale(s.card, s.card, s.card); M.setPosition(x + 0.56, TOP, s.z); cardI.setMatrixAt(j, M); cardI.setColorAt(j, h[1] != null && h[1] < 0 ? col.no : col.card);
      });
      [mineI, themI, cardI].forEach(function (m) { m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; });
      pieces.forEach(function (p, i) { var t = d.terms[i], z = stopZ(t.at, t.mine.length), far = Math.abs(z - p.position.z); p.position.z = ease(p.position.z, z, dt); p.position.y = TOP + (dt ? Math.min(0.35, far * 0.25) : 0); });
      drop = Math.max(0, drop - dt * 3); seal.position.y = TOP + drop * drop * 3.2;
    }
    var v = new T.Vector3(), ends = [el.querySelector('[data-r=far]'), el.querySelector('[data-r=near]')];
    function pin(node, x, y, z) { v.set(x, y, z).project(ctx.camera); node.style.left = ((v.x + 1) / 2 * el.clientWidth).toFixed(1) + 'px'; node.style.top = ((1 - v.y) / 2 * el.clientHeight).toFixed(1) + 'px'; }
    function look(w, h) {
      var tall = w / h < 1.15, pts = [[-W / 2, 0.4, -D / 2], [W / 2, 0.4, -D / 2], [-W / 2, 0, D / 2], [W / 2, 0, D / 2], [-W / 2 + 1, 2.0, -D / 2 + 1], [W / 2 - 1, 2.0, -D / 2 + 1]].map(function (p) { return new T.Vector3(p[0], p[1], p[2]); });
      k.fit(tall ? [0.05, 1.5, 1] : [0.1, 0.92, 1], pts, tall ? [0.96, 0.86] : [0.94, 0.82]);
      Array.prototype.forEach.call(tags.children, function (t, i) { pin(t, X[i], 0.1, D / 2 + 0.12); t.style.maxWidth = Math.floor(w / n) + 'px'; });
      pin(ends[0], 0, 0.6, -D / 2); pin(ends[1], 0, -0.1, D / 2);
    }
    var mo = new MutationObserver(redo), mq = matchMedia('(prefers-color-scheme: dark)');
    function redo() { tint(); settle(0); if (el.__nd) el.__nd.redraw(); }
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] }); mq.addEventListener('change', redo);
    tint(); change(); settle(0);
    return {
      change: function () { change(); if (ctx.still) settle(0); },
      frame: function (t, dt) { if (!ctx.still) settle(dt); },
      resize: look,
      pick: function (o) { var s = o.userData.stop; if (s && onPick && !get().locked) onPick(s.t, s.i); },
      dispose: function () { mo.disconnect(); mq.removeEventListener('change', redo); }
    };
  }

  /* ---------------------------------------------------------------- the offers as points */
  DC.dance = function (el, json) {
    var d = JSON.parse(json), narrow = (el.clientWidth || window.innerWidth) < 620, W = narrow ? 420 : 720, H = narrow ? 400 : 420, L = narrow ? 58 : 70, B = 48, R = 18, Tp = 20;
    var pts = d.path.map(function (p) { return [p.them, p.you]; }).concat(d.edge, [[0, 0]], d.deal ? [[d.them, d.you]] : []);
    var xs = pts.map(function (p) { return p[0]; }), ys = pts.map(function (p) { return p[1]; });
    var x0 = Math.min.apply(null, xs), x1 = Math.max.apply(null, xs), y0 = Math.min.apply(null, ys), y1 = Math.max.apply(null, ys);
    var px = (x1 - x0) * 0.07 || 1000, py = (y1 - y0) * 0.07 || 1000; x0 -= px; x1 += px; y0 -= py; y1 += py;
    function X(v) { return L + (v - x0) / (x1 - x0) * (W - L - R); } function Y(v) { return H - B - (v - y0) / (y1 - y0) * (H - B - Tp); }
    var s = '<svg viewBox="0 0 ' + W + ' ' + H + '" class="dcn-dance" role="img" aria-label="Your offers and theirs: what each package was worth to both sides. The list below the chart says the same in numbers.">';
    s += '<rect x="' + X(0) + '" y="' + Tp + '" width="' + (W - R - X(0)) + '" height="' + (Y(0) - Tp) + '" fill="var(--c-brand)" opacity=".08"/>';
    s += '<line x1="' + L + '" y1="' + Y(0) + '" x2="' + (W - R) + '" y2="' + Y(0) + '" class="ax"/><line x1="' + X(0) + '" y1="' + Tp + '" x2="' + X(0) + '" y2="' + (H - B) + '" class="ax"/>';
    s += '<text x="' + (W - R) + '" y="' + (H - 14) + '" text-anchor="end" class="lb">worth more to them</text><text x="' + L + '" y="' + (H - 14) + '" class="lb">their walk-away is the upright line</text>' +
      '<text transform="translate(' + (narrow ? 16 : 20) + ' ' + Tp + ') rotate(-90)" text-anchor="end" class="lb">worth more to you</text><text x="' + (L - 6) + '" y="' + (Y(0) + 4) + '" text-anchor="end" class="lb">$0</text>';
    if (d.edge.length > 1) s += '<polyline class="edge" points="' + d.edge.map(function (p) { return X(p[0]).toFixed(1) + ',' + Y(p[1]).toFixed(1); }).join(' ') + '"/>';
    ['them', 'you'].forEach(function (who) {
      var ps = d.path.filter(function (p) { return p.by === who; });
      s += '<polyline class="way ' + who + '" points="' + ps.map(function (p) { return X(p.them).toFixed(1) + ',' + Y(p.you).toFixed(1); }).join(' ') + '"/>';
      ps.forEach(function (p, i) { s += '<g class="pt ' + who + '"><circle cx="' + X(p.them).toFixed(1) + '" cy="' + Y(p.you).toFixed(1) + '" r="11"/><text x="' + X(p.them).toFixed(1) + '" y="' + (Y(p.you) + 4).toFixed(1) + '" text-anchor="middle">' + (i + 1) + '</text></g>'; });
    });
    if (d.better_you != null && d.left > 0) s += '<circle cx="' + X(Math.max(d.them, 0)).toFixed(1) + '" cy="' + Y(d.better_you).toFixed(1) + '" r="9" class="better"/>';
    if (d.deal) s += '<circle cx="' + X(d.them).toFixed(1) + '" cy="' + Y(d.you).toFixed(1) + '" r="17" class="got"/>';
    el.innerHTML = s + '</svg><p class="dcn-key"><span class="you">your offers, in order</span><span class="them">theirs</span><span class="edge">the best possible deals</span>' + (d.deal ? '<span class="got">what you signed</span>' : '') + (d.left > 0 ? '<span class="better">better for you, the same for them</span>' : '') + '</p>';
  };

  /* ---------------------------------------------------------------- your own deal: every package, in the browser */
  DC.solve = function (json, walk, limit) {
    var ts = JSON.parse(json), list = [], count = 1; ts.forEach(function (t) { count *= t.mine.length; });
    if (count > 200000) return JSON.stringify({ count: count, too_many: true });
    (function go(k, m, th, p) { if (k === ts.length) { list.push([m - walk, th - limit, p]); return; } ts[k].mine.forEach(function (x, i) { go(k + 1, m + x, th + ts[k].them[i], p.concat(i)); }); })(0, 0, 0, []);
    var ok = list.filter(function (x) { return x[0] >= -1e-6 && x[1] >= -1e-6; }), out = { count: count, ok: ok.length, zone: ok.length > 0 };
    function pick(f) { return ok.reduce(function (a, b) { return !a || f(b) > f(a) + 1e-9 ? b : a; }, null); }
    function pack(x) { return x && { you: x[0], them: x[1], pkg: x[2] }; }
    if (ok.length) {
      var joint = pick(function (x) { return x[0] + x[1] + Math.min(x[0], x[1]) * 1e-6; }), J = joint[0] + joint[1];
      out.joint = pack(joint); out.top = pack(pick(function (x) { return x[0] + x[1] * 1e-6; }));
      /* an opening that still leaves them a quarter of the best total, then other packages worth (almost) the same to you */
      var open = pick(function (x) { return x[1] >= J * 0.25 - 1e-6 ? x[0] + x[1] * 1e-6 : -1e9; }); if (open[1] < J * 0.25 - 1e-6) open = joint;
      var band = Math.max(1, J * 0.04), near = ok.filter(function (x) { return Math.abs(x[0] - open[0]) <= band; }).sort(function (a, b) { return b[1] - a[1]; }), three = [open];
      function far(x) { return three.every(function (y) { return x[2].filter(function (v, i) { return v !== y[2][i]; }).length >= Math.min(2, ts.length); }); }
      near.forEach(function (x) { if (three.length < 3 && far(x)) three.push(x); });
      out.three = three.map(pack);
    } else {
      var close = list.reduce(function (a, b) { var g = function (x) { return Math.min(0, x[0]) + Math.min(0, x[1]); }; return !a || g(b) > g(a) + 1e-9 ? b : a; }, null);
      out.close = pack(close);
    }
    /* what to trade: a step that costs you little and is worth a lot to them, and the other way round */
    out.trades = ts.map(function (t, k) { var a = Math.max.apply(null, t.mine) - Math.min.apply(null, t.mine), b = Math.max.apply(null, t.them) - Math.min.apply(null, t.them); return { t: k, you: a, them: b, same: t.mine[t.mine.length - 1] > t.mine[0] === t.them[t.them.length - 1] > t.them[0] && a > 0 && b > 0 }; });
    return JSON.stringify(out);
  };
  DC.money = money;
})();
