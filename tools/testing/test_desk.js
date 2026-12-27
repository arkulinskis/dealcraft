/* node tools/testing/test_desk.js <folder for the Word file>
   The day-rate sum against examples worked out by hand, what the price trainer measures on made-up loudness, and the Word file. */
const fs = require('fs'), path = require('path'), assert = require('assert');
const A = path.join(__dirname, '../../theme/assets');
global.document = {}; global.window = global;
for (const f of ['dc-rate.js', 'dc-desk.js']) (0, eval)(fs.readFileSync(path.join(A, f), 'utf8'));
const calc = d => DCRate.calc(Object.assign({ hours: '8', cur: '$' }, d));
/* 60,000 / 0.75 = 80,000; + 10,000 = 90,000; (260 - 35) x 4 / 5 = 180 days; 90,000 / 180 = 500 */
let r = calc({ keep: '60,000', tax: '25', costs: '10000', week: '5', off: '35', unpaid: '1' });
assert.deepStrictEqual([r.before, r.needed, r.paid, r.day, r.hour, r.more20], [80000, 90000, 180, 500, 62.5, 45]);
/* 48,000 / 0.8 = 60,000; + 4,000 = 64,000; (260 - 60) x 4 / 5 = 160 days; 64,000 / 160 = 400 */
r = calc({ keep: '48k', tax: '20', costs: '4,000', week: '5', off: '60', unpaid: '1' });
assert.deepStrictEqual([r.needed, r.paid, r.day], [64000, 160, 400]);
/* 90,000 / 0.75 = 120,000; (156 - 24) x 2 / 3 = 88 days; 120,000 / 88 = 1,363.636 */
r = calc({ keep: '90000', tax: '25', costs: '0', week: '3', off: '24', unpaid: '1' });
assert.deepStrictEqual([r.paid, r.day, r.round], [88, 1363.64, 1370]);
assert(!calc({ keep: '1', tax: '', week: '5', off: '0', unpaid: '0' }).ok && !calc({ keep: '1', tax: '91', week: '5', off: '0', unpaid: '0' }).ok && !calc({ keep: '1', tax: '1', week: '1', off: '52', unpaid: '0' }).ok);

/* 0.5 s quiet, 1.0 s voice, 0.4 s gap, 0.6 s voice, 3.0 s quiet, voice again */
const lv = [], add = (s, v) => { for (let i = 0; i < Math.round(s / 0.02); i++) lv.push(v); };
add(0.5, 0.002); add(1, 0.1); add(0.4, 0.002); add(0.6, 0.08); add(3, 0.002); add(1, 0.1);
let m = DCD.voice.measure(lv, 0.02);
const near = (a, b) => assert(Math.abs(a - b) <= 0.03, a + ' is not ' + b);
near(m.speech, 2); near(m.silence, 3); near(m.longest, 0.4); assert(m.heard && m.again && m.gaps === 1);
assert.strictEqual(DCD.voice.measure(new Array(200).fill(0.002), 0.02).heard, false);

/* the Word file */
const opt = (i, best) => ({ i, name: 'Option & ' + i, what: ['One <thing>'], price: 600000, taxes: [{ label: 'GST 5%', cents: 30000 }], total: 630000, deposit: 315000, rest: 315000, best });
const p = { title: 'A “title”', client: 'C', contact: '', name: 'N', business: '', reach: '', date: '', problem: 'P\nQ', outcome: '', measure: '', options: [opt(1), opt(2, true)], terms: ['T'], cur: '$', taxed: true };
assert.deepStrictEqual(DCD.rows(p.options[0], '$').map(x => x[1]), ['$6,000.00', '$300.00', '$6,300.00', '$3,150.00', '$3,150.00']);
if (process.argv[2]) fs.writeFileSync(path.join(process.argv[2], 'proposal.docx'), DCD.docx(p));
console.log('DESK JS OK');
