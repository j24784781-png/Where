'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// 2.1.5 (Trial) the Stance card's one-tap presets and its safe range (ui/car-stance.js): node engine/test_car_215_node.cjs
// No packages, no browser, no network. Reads engine/neon/stance.json and engine/neon/car_editor.json.
//   node engine/test_car_215_node.cjs                   the checks
//   node engine/test_car_215_node.cjs --picks in out    for engine/test_car_215.py: every preset of the real cars in `in`
//                                                        ({cars: [{key, kind, words, factory, now, gap0, refused}], shop}) into `out`
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const root = path.join(__dirname, '..');
global.window = {};
require(path.join(root, 'ui', 'car-stance.locales.js'));
const S = require(path.join(root, 'ui', 'car-stance.js'));
const data = JSON.parse(fs.readFileSync(path.join(__dirname, 'neon', 'stance.json'), 'utf8'));
const ce = JSON.parse(fs.readFileSync(path.join(__dirname, 'neon', 'car_editor.json'), 'utf8'));
const chunk = t => String(t || '').match(/.{8}/g) || [];

if (process.argv[2] === '--picks') {
  const inp = JSON.parse(fs.readFileSync(process.argv[3], 'utf8')), out = {};
  for (const c of inp.cars) {
    const refused = new Set(c.refused || []);
    const ctx = {car: {hash: c.hash, kind: c.kind}, words: c.words, factory: c.factory, now: c.now, gap0: c.gap0, shop: inp.shop, mayNot: w => (refused.has(w) ? 'refused' : ''), set() {}};
    out[c.key] = Object.fromEntries(S.PRESETS.map(([id]) => { const r = S.preset(ctx, id); return [id, {ok: r.ok, why: r.why, picks: r.picks, over: r.over}]; }));
  }
  fs.writeFileSync(process.argv[4], JSON.stringify(out));
  process.exit(0);
}

let n = 0;
const ok = (v, what) => { n++; assert.ok(v, what); };
const eq = (a, b, what) => { n++; assert.deepEqual(a, b, what); };
const word = (p, k) => Object.keys(data.steps).find(w => data.steps[w][0] === p && data.steps[w][1] === k && (!p.startsWith('suspension') || S.PROVEN.has(w)));
const shop = S.shopRanges(Object.fromEntries(Object.entries(ce.cars).map(([h, o]) => [h, Object.fromEntries(Object.entries(o).map(([p, x]) => [p, chunk(x)]))])));

// A the game's shop ranges: every model's own steps, as the game's values
ok(shop.suspension && shop.suspension[0] < 0 && shop.suspension[1] > 0, 'A heights: the game sells lower and higher ' + JSON.stringify(shop.suspension));
for (const [p, [lo, hi]] of Object.entries(shop)) ok(Object.values(ce.cars).some(o => chunk(o[p]).some(w => S.valueOf(w) === lo)) && Object.values(ce.cars).some(o => chunk(o[p]).some(w => S.valueOf(w) === hi)), 'A the range ends are real own steps: ' + p);

// B a plain car with no own steps: every preset of a car, none for bikes; one step back is the card's job (setMany)
const car = (over = {}) => Object.assign({car: {hash: '1044926f', kind: 'super'}, words: {}, factory: {}, now: {}, shop, mayNot: () => '', set() {}}, over);
const ids = S.PRESETS.map(x => x[0]);
eq(ids, ['lowered', 'stance', 'slammed', 'lifted', 'squat', 'donk', 'bike'], 'B seven presets');
const low = S.preset(car(), 'lowered');
ok(low.ok && S.valueOf(low.picks.suspension) === -4 && low.over.length === 0, 'B Lowered: 4 cm lower, inside what the game sells');
ok(Object.entries(low.picks).every(([p, w]) => p === 'suspension' || w === null), 'B a preset takes the card\'s other picks off (null), nothing else');
ok(S.preset(car(), 'slammed').why === 'pNoGround', 'B Slammed needs the ground (no 3D, no measured gap): said, not guessed');
const sl = S.preset(car({gap0: 9}), 'slammed');
ok(sl.ok && S.valueOf(sl.picks.suspension) === -9, 'B Slammed with a measured gap of 9 cm: 9 cm lower, never under the ground');
const sl2 = S.preset(car({gap0: 9, gap: 6}), 'slammed');
ok(sl2.ok && S.valueOf(sl2.picks.suspension) === -6, 'B the gap measured live in 3D goes before the file\'s');
const lowGround = S.preset(car({gap0: 3}), 'lowered');
ok(lowGround.ok && S.valueOf(lowGround.picks.suspension) === -3, 'B Lowered on a car 3 cm over the ground: 3 cm, not 4 (never into the ground)');
const lf = S.preset(car(), 'lifted');
ok(lf.ok && S.valueOf(lf.picks.suspension) === 12 && S.stepOf(lf.picks.wheel_size || lf.picks.wheel_size_rear || '') !== null, 'B Lifted truck: 12 cm higher and bigger wheels');
const sq = S.preset(car(), 'squat');
ok(sq.ok && S.valueOf(sq.picks.suspension_front) === 5 && S.valueOf(sq.picks.suspension_rear) === -5 && sq.picks.suspension === null, 'B Squat: front 5 up, rear 5 down, no height for both');
const dk = S.preset(car(), 'donk');
const rimMax = Math.max(...[...S.STEPS].filter(([, [p]]) => p === 'wheel_rim_size').map(([, [, k]]) => k));
ok(dk.ok && S.valueOf(dk.picks.wheel_rim_size) === rimMax && dk.over.includes('wheel_rim_size') === (rimMax > shop.wheel_rim_size[1]), 'B Donk: the biggest rim size, marked past the shop when the game sells none so big');
ok(S.preset(car(), 'bike').why === 'pBike' && S.preset(car({car: {kind: 'motorcycle'}}), 'lowered').why === 'pBike', 'B bike presets only on bikes, car presets not on bikes');
// relative to the factory height: a car lowered 4 from the factory gets 4 more
const f4 = word('suspension', -4);
const rel = S.preset(car({factory: {suspension: f4}, now: {suspension: f4}, words: {suspension: [f4]}}), 'lowered');
ok(rel.ok && S.valueOf(rel.picks.suspension) === -8, 'B Lowered counts from the factory height (-4 -> -8)');
// what mayNot refuses is never picked
const refuse = word('suspension', -4);
const r2 = S.preset(car({mayNot: w => (w === refuse ? 'no' : '')}), 'lowered');
ok(r2.ok && r2.picks.suspension !== refuse && Math.abs(S.valueOf(r2.picks.suspension) + 4) === 1, 'B a step the engine refuses is never picked: the next one');
// on: a preset whose places stand as it says
const now = Object.fromEntries(Object.entries(low.picks).filter(([, w]) => w !== null));
ok(S.presetOn(car({now}), low) && !S.presetOn(car(), low), 'B on when the car stands so, off else');

// C the safe range: what the game sells, widened by the car's own; heights never under the ground
eq(S.safeRange(car(), 'suspension'), shop.suspension, 'C heights: the game\'s shop range');
ok(!S.outside(car(), 'suspension', -4) && S.outside(car(), 'suspension', shop.suspension[0] - 1) && S.outside(car({gap0: 3}), 'suspension', -4), 'C outside: past the shop, or under the ground');
const rimF = word('wheel_rim_size', 8);
eq(S.safeRange(car({factory: {wheel_rim_size: rimF}}), 'wheel_rim_size'), [shop.wheel_rim_size[0] - 8, shop.wheel_rim_size[1] - 8], 'C wheel steps count from the factory step');

// D the card: the presets first, greyed with why, the safe band, the legend; 10 languages of every new word
const html = S.html(car());
ok(/data-cs-pre="lowered"/.test(html) && /id="cs-pre-slammed"[^>]*disabled/.test(html) && !/data-cs-pre="bike"/.test(html), 'D the card: presets, Slammed greyed without the ground, no bike preset on a car');
ok(/class="cs-safe"/.test(S.html(car({others: true}))) && /cs-legend/.test(html), 'D the safe band on the sliders (other cars\' steps shown) and its legend');
ok(/class="cs-gzone"/.test(S.html(car({gap0: 9, others: true}))) && !/class="cs-gzone"/.test(S.html(car({others: true}))), 'D the ground zone only when the ground is known');
const C = global.window.CARSTANCE_COPY, L = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'], marks = t => [...String(t).matchAll(/\{\w+\}/g)].map(m => m[0]).sort().join();
const keys = ['presets', 'presetNote', 'pNo', 'pNoGround', 'pOver', 'safe', 'inGround', 'overSafe', ...ids.flatMap(i => ['p_' + i, 'd_' + i])];
ok(L.every(l => keys.every(k => C[l][k] && marks(C[l][k]) === marks(C.en[k]) && (l === 'en' || k === 'p_stance' || k === 'p_squat' || k === 'p_donk' || C[l][k] !== C.en[k] || /^(Stance|Squat|Donk)$/.test(C[l][k])))), 'D every new word in 10 languages');

console.log(`test_car_215_node: ${n} checks passed`);
