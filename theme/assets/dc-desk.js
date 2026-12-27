/* Browser engines of the Deal Desk (Python decides everything else):
     DCD.paper(el, json)            draws a proposal (deskmath.proposal) as a page of paper, text only, for the screen and the printer
     DCD.word(json, name)           saves the same proposal as a real Word file (.docx), made here in the browser
     DCD.save(name, type, text)     saves a text as a file      DCD.copy(text) -> true / false
     DCD.print()                    prints the paper
     DCD.voice                      the price nerve trainer: open() asks for the microphone, start(), stop() -> what was measured, close()
   The sound of the trainer is kept in this page's memory for listening back, never stored and never sent. */
(function (root) {
  'use strict';
  var D = root.DCD = {}, doc = root.document;
  function letters(cur) { return /^[a-z]+$/i.test(cur); }
  function money(c, cur) {
    cur = cur || '$';
    var s = (c / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    return letters(cur) ? s + ' ' + cur : cur + s;
  }

  /* ---------------------------------------------------------------- the proposal as a list of blocks: one source for paper and Word */
  D.blocks = function (p) {
    var b = [], who = [p.contact, p.client].filter(Boolean).join(', '), by = [p.name, p.business].filter(Boolean).join(', ');
    if (p.example) b.push(['note', 'Example. The names and numbers are invented.']);
    b.push(['title', p.title]);
    if (who) b.push(['p', 'For ' + who]);
    if (by) b.push(['p', 'From ' + by + (p.reach ? ', ' + p.reach : '')]); else if (p.reach) b.push(['p', p.reach]);
    if (p.date) b.push(['p', p.date]);
    [['The problem', p.problem], ['What will be different', p.outcome], ['How we will know', p.measure]].forEach(function (x) {
      if (x[1]) { b.push(['h', x[0]]); x[1].split('\n').forEach(function (t) { if (t.trim()) b.push(['p', t.trim()]); }); }
    });
    if (p.options.length) b.push(['h', p.options.length > 1 ? 'Your options' : 'The offer'], ['options', p.options]);
    if (p.terms.length) b.push(['h', 'Terms'], ['list', p.terms]);
    return b;
  };
  D.rows = function (o, cur) {
    if (o.price === null) return [];
    var r = [[o.taxes.length ? 'Price' : 'Total', money(o.price, cur)]];
    o.taxes.forEach(function (t) { r.push([t.label, money(t.cents, cur)]); });
    if (o.taxes.length) r.push(['Total', money(o.total, cur)]);
    if (o.deposit) r.push(['When you say yes', money(o.deposit, cur)], ['At the end', money(o.rest, cur)]);
    return r;
  };

  D.paper = function (el, json) {
    var p = JSON.parse(json);
    el.textContent = '';
    function add(tag, text, to, cls) { var x = doc.createElement(tag); if (text != null) x.textContent = text; if (cls) x.className = cls; (to || el).appendChild(x); return x; }
    D.blocks(p).forEach(function (b) {
      if (b[0] === 'title') add('h2', b[1], el, 'dsk-p-title');
      else if (b[0] === 'h') add('h3', b[1]);
      else if (b[0] === 'note') add('p', b[1], el, 'dsk-p-note');
      else if (b[0] === 'p') add('p', b[1]);
      else if (b[0] === 'list') { var u = add('ul'); b[1].forEach(function (t) { add('li', t, u); }); }
      else {
        var g = add('div', null, el, 'dsk-p-opts');
        b[1].forEach(function (o) {
          var c = add('div', null, g, 'dsk-p-opt' + (o.best ? ' best' : ''));
          add('h4', o.name, c); if (o.best) add('p', 'What I suggest', c, 'dsk-p-best');
          var l = add('ul', null, c); o.what.forEach(function (t) { add('li', t, l); });
          var d = add('dl', null, c);
          D.rows(o, p.cur).forEach(function (r) { var w = add('div', null, d, r[0] === 'Total' ? 'tot' : ''); add('dt', r[0], w); add('dd', r[1], w); });
        });
      }
    });
  };

  /* ---------------------------------------------------------------- Word: a .docx is a zip with a few XML files; stored, not compressed */
  var TABLE = null;
  function crc(u) {
    if (!TABLE) { TABLE = []; for (var n = 0; n < 256; n++) { var c = n; for (var k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; TABLE[n] = c >>> 0; } }
    var x = 0xFFFFFFFF; for (var i = 0; i < u.length; i++) x = TABLE[(x ^ u[i]) & 255] ^ (x >>> 8); return (x ^ 0xFFFFFFFF) >>> 0;
  }
  function zip(files) {
    var enc = new TextEncoder(), parts = [], dir = [], at = 0;
    function head(sig, f, extra) {
      var a = new Uint8Array(extra ? 46 : 30), v = new DataView(a.buffer), o = extra ? 2 : 0;
      v.setUint32(0, sig, true); if (extra) v.setUint16(4, 20, true);
      v.setUint16(4 + o, 20, true); v.setUint16(6 + o, 0x0800, true); v.setUint16(12 + o, 0x5C21, true);   /* 1 January 2026 */
      v.setUint32(14 + o, f.crc, true); v.setUint32(18 + o, f.data.length, true); v.setUint32(22 + o, f.data.length, true); v.setUint16(26 + o, f.name.length, true);
      if (extra) v.setUint32(42, f.at, true);
      return a;
    }
    files.forEach(function (x) { var f = { name: enc.encode(x[0]), data: enc.encode(x[1]), at: at }; f.crc = crc(f.data); parts.push(head(0x04034b50, f), f.name, f.data); at += 30 + f.name.length + f.data.length; dir.push(f); });
    var size = 0; dir.forEach(function (f) { parts.push(head(0x02014b50, f, true), f.name); size += 46 + f.name.length; });
    var e = new Uint8Array(22), v = new DataView(e.buffer);
    v.setUint32(0, 0x06054b50, true); v.setUint16(8, dir.length, true); v.setUint16(10, dir.length, true); v.setUint32(12, size, true); v.setUint32(16, at, true);
    parts.push(e);
    var all = new Uint8Array(at + size + 22), i = 0; parts.forEach(function (p) { all.set(p, i); i += p.length; });
    return all;
  }
  function esc(s) { return String(s).replace(/[^\x09\x20-\uD7FF\uE000-\uFFFD\uD800-\uDFFF]/g, '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
  function run(t, bold) { return '<w:r>' + (bold ? '<w:rPr><w:b/></w:rPr>' : '') + '<w:t xml:space="preserve">' + esc(t) + '</w:t></w:r>'; }
  function para(t, style, bold, keep) { return '<w:p><w:pPr>' + (style ? '<w:pStyle w:val="' + style + '"/>' : '') + (keep ? '<w:keepNext/>' : '') + '</w:pPr>' + run(t, bold) + '</w:p>'; }
  D.docx = function (p) {
    var W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main', body = '';
    D.blocks(p).forEach(function (b) {
      if (b[0] === 'title') body += para(b[1], 'Title');
      else if (b[0] === 'h') body += para(b[1], 'Heading1');
      else if (b[0] === 'list') b[1].forEach(function (t) { body += para(t, 'ListBullet'); });
      else if (b[0] === 'options') b[1].forEach(function (o) {
        body += para(o.name + (o.best ? ' (what I suggest)' : ''), 'Heading2');
        o.what.forEach(function (t) { body += para(t, 'ListBullet'); });
        var rows = D.rows(o, p.cur);
        if (rows.length) {
          body += '<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblBorders><w:insideH w:val="single" w:sz="4" w:color="C8D4D4"/><w:bottom w:val="single" w:sz="4" w:color="C8D4D4"/></w:tblBorders></w:tblPr><w:tblGrid><w:gridCol w:w="6000"/><w:gridCol w:w="3000"/></w:tblGrid>';
          rows.forEach(function (r) { var t = r[0] === 'Total'; body += '<w:tr><w:tc><w:tcPr><w:tcW w:w="6000" w:type="dxa"/></w:tcPr>' + para(r[0], '', t) + '</w:tc><w:tc><w:tcPr><w:tcW w:w="3000" w:type="dxa"/></w:tcPr><w:p><w:pPr><w:jc w:val="right"/></w:pPr>' + run(r[1], t) + '</w:p></w:tc></w:tr>'; });
          body += '</w:tbl><w:p/>';
        }
      });
      else body += para(b[1]);
    });
    function style(id, name, size, color, before) { return '<w:style w:type="paragraph" w:styleId="' + id + '"><w:name w:val="' + name + '"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="' + before + '" w:after="80"/></w:pPr><w:rPr><w:b/><w:color w:val="' + color + '"/><w:sz w:val="' + size + '"/></w:rPr></w:style>'; }
    var X = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n', T = 'application/vnd.openxmlformats-officedocument.wordprocessingml.', RT = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships';
    return zip([
      ['[Content_Types].xml', X + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="' + T + 'document.main+xml"/><Override PartName="/word/styles.xml" ContentType="' + T + 'styles+xml"/><Override PartName="/word/numbering.xml" ContentType="' + T + 'numbering+xml"/></Types>'],
      ['_rels/.rels', X + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="' + RT + '/officeDocument" Target="word/document.xml"/></Relationships>'],
      ['word/_rels/document.xml.rels', X + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="' + RT + '/styles" Target="styles.xml"/><Relationship Id="rId2" Type="' + RT + '/numbering" Target="numbering.xml"/></Relationships>'],
      ['word/numbering.xml', X + '<w:numbering xmlns:w="' + W + '"><w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="\u2022"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="400" w:hanging="260"/></w:pPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>'],
      ['word/styles.xml', X + '<w:styles xmlns:w="' + W + '"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="22"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="100" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>' +
        style('Title', 'Title', 44, '0D2326', 0) + style('Heading1', 'heading 1', 28, '0B6E6E', 320) + style('Heading2', 'heading 2', 24, '0D2326', 220) +
        '<w:style w:type="paragraph" w:styleId="ListBullet"><w:name w:val="List Bullet"/><w:basedOn w:val="Normal"/><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr><w:spacing w:after="40"/></w:pPr></w:style></w:styles>'],
      ['word/document.xml', X + '<w:document xmlns:w="' + W + '"><w:body>' + body + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1200" w:right="1200" w:bottom="1200" w:left="1200" w:header="600" w:footer="600" w:gutter="0"/></w:sectPr></w:body></w:document>']]);
  };
  function download(name, blob) {
    var a = doc.createElement('a'), u = URL.createObjectURL(blob);
    a.href = u; a.download = String(name).replace(/[\\/:*?"<>|\x00-\x1f]+/g, ' ').trim().slice(0, 90) || 'dealcraft';
    doc.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(u); }, 30000);
    D.last = { name: a.download, size: blob.size };
  }
  D.word = function (json, name) { download(name, new Blob([D.docx(JSON.parse(json))], { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' })); };
  D.save = function (name, type, text) { download(name, new Blob([(type === 'text/csv' ? '\ufeff' : '') + text], { type: type + ';charset=utf-8' })); };
  D.copy = function (text) {
    if (root.navigator.clipboard && root.isSecureContext) return root.navigator.clipboard.writeText(text).then(function () { return true; }, function () { return old(text); });
    return old(text);
  };
  function old(text) { var t = doc.createElement('textarea'); t.value = text; t.style.cssText = 'position:fixed;top:0;opacity:0'; doc.body.appendChild(t); t.select(); var ok = false; try { ok = doc.execCommand('copy'); } catch (e) {} t.remove(); return ok; }
  D.print = function () { root.print(); };

  /* ---------------------------------------------------------------- the price nerve trainer */
  var V = D.voice = {}, S = null, FRAME = 0.02, JOIN = 1.0, PAUSE = 0.3, SHORT = 0.1;

  /* What can be measured from loudness alone. levels: one RMS value for each frame of dt seconds, starting when recording starts.
     The limit between voice and silence is three times the quietest tenth of the recording, and at least 0.008.
     Voices closer than JOIN seconds belong to one sentence; the gaps of PAUSE seconds or more inside it are counted.
     The silence starts where the first sentence ends and lasts until you speak again, or until you press stop. */
  V.measure = function (levels, dt) {
    var sorted = levels.slice().sort(function (a, b) { return a - b; }), floor = sorted.length ? sorted[Math.floor(sorted.length * 0.1)] : 0, limit = Math.max(0.008, floor * 3), runs = [], cur = null;
    levels.forEach(function (v, i) {
      if (v > limit) { if (cur && (i - cur[1]) * dt <= 0.12) cur[1] = i + 1; else { cur = [i, i + 1]; runs.push(cur); } }
    });
    runs = runs.filter(function (r) { return (r[1] - r[0]) * dt >= SHORT; });
    var total = levels.length * dt;
    if (!runs.length) return { heard: false, total: total };
    var end = runs[0][1], gaps = [], next = null;
    for (var i = 1; i < runs.length; i++) {
      var g = (runs[i][0] - end) * dt;
      if (g >= JOIN) { next = runs[i][0]; break; }
      if (g >= PAUSE) gaps.push(g);
      end = runs[i][1];
    }
    return { heard: true, total: total, start: runs[0][0] * dt, speech: (end - runs[0][0]) * dt, gaps: gaps.length, longest: gaps.length ? Math.max.apply(null, gaps) : 0,
      silence: ((next === null ? levels.length : next) - end) * dt, again: next !== null };
  };

  V.can = function () { return !!(root.navigator.mediaDevices && root.navigator.mediaDevices.getUserMedia && (root.AudioContext || root.webkitAudioContext)); };
  /* asks for the microphone; answers '' when it is open, else why not */
  V.open = async function () {
    if (S) return '';
    if (!V.can()) return 'This browser has no microphone access here.';
    try {
      var st = await root.navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } });
      var AC = root.AudioContext || root.webkitAudioContext, ac = new AC(), an = ac.createAnalyser();
      an.fftSize = 1024; ac.createMediaStreamSource(st).connect(an); if (ac.state === 'suspended') await ac.resume();
      S = { stream: st, ac: ac, an: an, buf: new Float32Array(1024), levels: null, url: null, rec: null };
      return '';
    } catch (e) { return e.name === 'NotAllowedError' ? 'The microphone was not allowed.' : e.name === 'NotFoundError' ? 'No microphone was found.' : 'The microphone could not be opened.'; }
  };
  V.start = function (meter) {
    if (!S) return false;
    V.forget(); S.levels = []; S.t0 = S.ac.currentTime; S.chunks = [];
    if (root.MediaRecorder) try { S.rec = new root.MediaRecorder(S.stream); S.rec.ondataavailable = function (e) { if (S && e.data.size) S.chunks.push(e.data); }; S.rec.start(); } catch (e) { S.rec = null; }
    var last = 0;
    S.timer = setInterval(function () {
      if (!S || !S.levels) return;
      S.an.getFloatTimeDomainData(S.buf); var n = 0; for (var i = 0; i < S.buf.length; i++) n += S.buf[i] * S.buf[i];
      last = Math.sqrt(n / S.buf.length);
      /* a timer can come late: every frame that has passed gets a value, so seconds stay seconds */
      var want = Math.floor((S.ac.currentTime - S.t0) / FRAME); while (S.levels.length < want) S.levels.push(last);
      if (meter && meter.isConnected) meter.style.setProperty('--lv', Math.min(1, last * 7).toFixed(3));
      if (want * FRAME > 60) S.levels.length = 3000;
    }, 20);
    return true;
  };
  V.stop = async function () {
    if (!S || !S.levels) return JSON.stringify({ heard: false, total: 0 });
    clearInterval(S.timer); var lv = S.levels, rec = S.rec; S.levels = null;
    if (rec && rec.state !== 'inactive') { await new Promise(function (r) { rec.onstop = r; rec.stop(); setTimeout(r, 1500); }); if (S && S.chunks.length) S.url = URL.createObjectURL(new Blob(S.chunks, { type: rec.mimeType })); }
    var out = V.measure(lv, FRAME); out.play = !!(S && S.url); return JSON.stringify(out);
  };
  V.play = function (audio) { if (S && S.url) { audio.src = S.url; audio.play(); } };
  V.forget = function () { if (S) { if (S.url) URL.revokeObjectURL(S.url); S.url = null; S.chunks = []; S.rec = null; } };
  V.close = function () { if (!S) return; clearInterval(S.timer); V.forget(); S.stream.getTracks().forEach(function (t) { t.stop(); }); S.ac.close(); S = null; };
  V.is_open = function () { return !!S; };
})(typeof window !== 'undefined' ? window : globalThis);
