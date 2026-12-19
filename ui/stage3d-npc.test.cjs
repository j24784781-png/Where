'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// Page test of another person's look on the 3D figure (ui/stage3d.js, 2026-12-17, the Look builder): node ui/stage3d-npc.test.cjs
// The real stage3d.js in a vm with a stand-in viewer, three.js and server (its two module imports pointed at the stand-ins, as
// ui/selftest.cjs does): the index read and checked again (readNpc), the base and hair swap (charFor), the body skin pieces left
// out (underSkin), setLook(who, pieces, {npc}) end to end (which body, mesh layers and hair the viewer gets, npc in the result
// and the 'ready' event, the player's own model for an unknown look, a look the site hasn't and a look whose body fails, the
// latest call wins, redraws keep the look), npcLooks / hasNpc / npcInfo, and the faces (faceUrl at once, face() as a Promise,
// 'stage3d-faces' on window; blob: URLs, two at a time, the newest first). No browser, WebGL, network or packages.
// 2.1.11 (section 11): NPC clothes (ui/npcwear-art.js): a piece Save Garage's index has no entry for is drawn with the first item
// named for it that the index has, in its own colour where that item takes one, named similar when it is a stand-in; a plain piece at
// an arm (holdRigid, the real three.js) goes onto the nearest arm bone and follows it.
// 2.1.3 (section 10, with the real three.js of ui/vendor): a look whose meshes are shaped for the player's body but bound to a
// skeleton of another build (Lucia's Arnica) is worn on the player's own skeleton (npcBones: its picture at rest kept, a mesh made
// for its own bind pose brought along, the clothes then sharing the bones, the look's own skeleton gone); a look on the player's
// skeleton already and a monster on its own build are left as they are; the hair colour (toneHair) and the redraws keep it.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const here = __dirname;
const SRC = fs.readFileSync(path.join(here, 'stage3d.js'), 'utf8');
let ok = 0, bad = 0;
const check = (x, what) => { if (x) ok++; else { bad++; console.log('  FAIL', what); } };
const wait = ms => new Promise(r => setTimeout(r, ms));
const until = async (f, n = 800) => { for (let i = 0; i < n && !f(); i++) await wait(2); return f(); };

// the player's index of a character (GET /api/stage3d/index/<who>) and the looks of other people (npc/<who>)
const ITEM = {top: '00000001', strand: '00000002', skin: '00000003'};
const INDEX = who => ({format: 'astra-stage3d/1', who, base: {web: {file: `body_${who}.glb`}, hd: {file: `hd_body_${who}.glb`}},
  hair: {web: {file: `hair_${who}.glb`}, hd: null}, layers: {aaaaaaaaaaaaaaaa: '11111111'}, shapes: [],
  items: {[ITEM.top]: {src: {web: {file: `${who}_top.glb`}}, slot: 'top', layer: '', hides: [], hair: false, similar: false},
    [ITEM.strand]: {src: {web: {file: `${who}_strand.glb`}}, slot: 'hair', layer: '', hides: [], hair: true, similar: false},
    [ITEM.skin]: {src: {web: {file: `${who}_skinup.glb`}}, slot: 'body upper', layer: '', hides: [], hair: false, similar: false}}});
const NPC = who => ({format: 'astra-npc3d/1', who, source: {}, looks: {
  vicki: {hash: '13ee48c8', kind: 'cast', base: {web: {file: `npc/${who}/vicki.n1.glb`, bytes: 10}, hd: {file: `npc/hd/${who}/vicki.n1.glb`, bytes: 20}},
    hair: {web: {file: `npc/${who}/vicki_hair.glb`, bytes: 5}}, layers: {bbbbbbbbbbbbbbbb: '22222222'}, skin: ['lower', 'upper'], own: ['eyecaps']},
  bald: {hash: '0000abcd', kind: 'people', base: {web: {file: `npc/${who}/bald.n1.glb`, bytes: 10}, hd: null}, hair: null, layers: {}, skin: [], own: ['upper']},
  broken: {hash: '0000beef', kind: 'people', base: {web: {file: `npc/${who}/broken.n1.glb`, bytes: 10}, hd: null},
    hair: {web: {file: `npc/${who}/broken_hair.glb`, bytes: 5}}, layers: {}, skin: [], own: []}}});

// a fresh page with the real stage3d.js. S: what the stand-in server answers (S.npc 'ok' | 'none' | 'offline' | 'odd'; S.bad:
// files that are broken; S.faces: hash -> 'ok' | 'none' | 'offline'); net.calls: every /api/stage3d path asked; net.hold:
// paths whose answer waits until released
function page(S = {}) {
  S = Object.assign({npc: 'ok', bad: new Set(), faces: {}}, S);
  const store = new Map([['astra.stage3d.on', '1']]), made = [], gates = new Map(), net = {calls: [], open: 0, most: 0, hold: new Map()};
  const any = () => new Proxy(function () {}, {get: (t, k) => k === 'then' || typeof k === 'symbol' ? undefined : k in t ? t[k] : (t[k] = any()), apply: () => any(), construct: () => any()});
  const el = () => { const kids = new Map(), e = {style: {}, dataset: {}, children: [], events: [], textContent: '', className: '', classList: {add() {}, remove() {}, toggle() {}, contains: () => false},
    setAttribute() {}, getAttribute: () => null, addEventListener() {}, removeEventListener() {}, append(...a) { e.children.push(...a); }, remove() { e.removed = true; },
    querySelector: s => { if (!kids.has(s)) kids.set(s, el()); return kids.get(s); }, querySelectorAll: () => [], dispatchEvent(ev) { e.events.push(ev); return true; }, getContext: () => any(), clientWidth: 400, clientHeight: 600};
    return e; };
  class Viewer {
    constructor(host) { made.push(this); this.host = host; this.slots = new Map(); this.base = null; this.ground = null; this.loads = [];
      this.renderer = {setPixelRatio() {}, setSize() {}, domElement: {toBlob: cb => cb({size: 1})}};
      return new Proxy(this, {get: (t, k) => k in t || k === 'then' || typeof k === 'symbol' ? t[k] : (t[k] = any())}); }
    async parse(buf) { const o = any(); o.file = buf.file; return o; }
    async loadBase(src, opts = {}) {
      this.loads.push({file: src.file, layers: opts.meshLayers, state: 'start'});
      await (gates.get(src.file) || Promise.resolve());
      if (S.bad.has(src.file + '#parse')) throw new Error('parse');
      this.slots.clear(); const root = any(); root.file = src.file; this.base = {root, bones: new Map(), rest: new Map()};
      this.loads[this.loads.length - 1].state = 'done';
      return root;
    }
    putSlot(k, obj, o = {}) { this.slots.set(k, {root: obj, file: obj.file, tint: o.tint == null ? null : o.tint}); }   // 2.1.11: and its colour
    removeSlot(k) { this.slots.delete(k); }
    clear() {}
    dispose() { this.disposed = true; }
  }
  const json = (status, obj) => ({ok: status === 200, status, json: async () => obj, arrayBuffer: async () => { throw new Error('json'); }, blob: async () => { throw new Error('json'); }});
  function answer(p) {
    if (p.startsWith('index/')) { const j = INDEX(p.slice(6)); if (S.items) Object.assign(j.items, S.items); return json(200, j); }   // 2.1.11: S.items, more pieces
    if (p.startsWith('npc/')) {
      const who = p.slice(4);
      return S.npc === 'ok' ? json(200, NPC(who)) : S.npc === 'none' ? json(404, {error: 'stage3d_missing'})
        : S.npc === 'odd' ? json(200, {format: 'astra-npc3d/2', who, looks: NPC(who).looks}) : json(502, {error: 'stage3d_offline'});
    }
    if (p.startsWith('face/')) {
      const f = S.faces[p.slice(5)] || 'none';
      return f === 'ok' ? {ok: true, status: 200, blob: async () => ({size: 26, type: 'image/webp', face: p.slice(5)})}
        : f === 'offline' ? json(502, {error: 'stage3d_offline'}) : json(404, {error: 'stage3d_missing'});
    }
    if (p.startsWith('file/')) {
      const f = p.slice(5);
      if (S.bad.has(f)) return json(502, {error: 'stage3d_bad'});
      return {ok: true, status: 200, arrayBuffer: async () => Object.assign(new ArrayBuffer(8), {file: f})};
    }
    return json(404, {error: 'not_found'});
  }
  const fetch = (url, o = {}) => {
    const p = String(url).replace(/^.*\/api\/stage3d\//, '');
    net.calls.push(p); net.open++; net.most = Math.max(net.most, net.open);
    const end = () => { net.open--; };
    return new Promise((resolve, reject) => {
      if (o.signal && o.signal.aborted) { end(); return reject(Object.assign(new Error('aborted'), {name: 'AbortError'})); }
      const go = () => { end(); resolve(answer(p)); };
      if (net.hold.has(p)) { net.hold.get(p).push(go); return; }
      setTimeout(go, p.startsWith('file/') ? 3 : 1);
    });
  };
  const said = [];                                                        // the events on window
  let blobs = 0;
  const sb = {console, Promise, Error, TypeError, JSON, Map, Set, Math, Object, Array, String, Number, Date, ArrayBuffer, Proxy, Symbol, RegExp,
    setTimeout, clearTimeout, setImmediate, queueMicrotask, performance, AbortController, fetch, TextDecoder,
    URL: class extends URL { static createObjectURL(b) { return 'blob:test/' + (++blobs) + '/' + (b && b.face || ''); } static revokeObjectURL() {} },
    requestAnimationFrame: f => setTimeout(f, 16), cancelAnimationFrame: clearTimeout, ResizeObserver: class { observe() {} disconnect() {} },
    localStorage: {getItem: k => store.get(k) ?? null, setItem: (k, v) => store.set(k, v), removeItem: k => store.delete(k)}, location: {href: 'http://127.0.0.1/ui/index.html'},
    document: {currentScript: {src: 'http://127.0.0.1/ui/stage3d.js'}, querySelectorAll: () => [], createElement: () => el(), head: el(), body: el(), documentElement: {lang: 'en'}, addEventListener() {}, getElementById: () => null},
    CustomEvent: class { constructor(t, o) { this.type = t; this.detail = o && o.detail; } }, dispatchEvent(ev) { said.push(ev); return true; }, addEventListener() {}};
  sb.window = sb; sb.__imp = spec => Promise.resolve(spec === 'three' ? any() : {Viewer});
  if (S.art) sb.NpcWearArt = S.art;                                       // 2.1.11: ui/npcwear-art.js's data, when the page has it
  vm.createContext(sb);
  new vm.Script(SRC.replace(/\bimport\(/g, '__imp('), {filename: 'stage3d.js'}).runInContext(sb);
  const T = sb.Stage3D;
  const mount = opts => { const host = el(), st = T.mount(host, Object.assign({pose: 'rest'}, opts)); return {st, host, v: () => made[made.length - 1]}; };
  const slots = v => Object.fromEntries([...v.slots].map(([k, s]) => [k, s.file]));
  const asked = p => net.calls.filter(c => c === p).length;
  return {T, S, sb, store, net, gates, made, el, mount, slots, asked, until, said};
}
const ready = host => host.events.filter(e => e.type === 'stage3d-ready').map(e => e.detail);
const failed = host => host.events.filter(e => e.type === 'stage3d-failed');

(async () => {
  // 0. the file's own rules stay: one request function (the editor's route), its two module imports
  check((SRC.match(/fetch\(/g) || []).length === 1 && SRC.includes('fetch(API + path') && (SRC.match(/\bimport\(/g) || []).length === 2,
    'stage3d.js still asks only through api() (one fetch) and has its two module imports');
  check(/Based on Save Garage by NotHGM \(https:\/\/github\.com\/NotHGM\/save-garage\), GPL-3\.0 with the\s*\/\/\s*additional terms in NOTICE-SaveGarage/.test(SRC),
    'the ported part names its source (Save Garage by NotHGM, GPL-3.0, NOTICE-SaveGarage)');

  // 1. readNpc: the editor's answer checked again
  {
    const {T} = page(), R = T._npc.read;
    const m = R(NPC('lucia'), 'lucia');
    check(m instanceof Map && [...m.keys()].join() === 'vicki,bald,broken', 'readNpc: the looks by id, in order', m && [...m.keys()]);
    const vk = m.get('vicki');
    check(JSON.stringify(vk) === JSON.stringify({hash: '13ee48c8', kind: 'cast', base: {web: {file: 'npc/lucia/vicki.n1.glb', bytes: 10},
      hd: {file: 'npc/hd/lucia/vicki.n1.glb', bytes: 20}}, hair: {web: {file: 'npc/lucia/vicki_hair.glb', bytes: 5}}, layers: {bbbbbbbbbbbbbbbb: '22222222'},
    skin: ['lower', 'upper']}), 'readNpc: a look keeps its hash, kind, base (web, hd), hair, mesh layers and whole skins', JSON.stringify(vk));
    check(m.get('bald').hair === null && m.get('bald').base.hd === null, 'readNpc: no hair, no hd: null');
    const j = NPC('lucia'), f = (file, bytes = 10) => ({web: {file, bytes}, hd: null}), L = j.looks;
    Object.assign(L, {Vicki: L.vicki, 'a-b': L.vicki, ['x'.repeat(65)]: L.vicki, other: {base: f('npc/jason/o.glb')}, climb: {base: f('npc/lucia/../x.glb')},
      deeper: {base: f('npc/lucia/sub/d.glb')}, web: {base: f('https://evil.example/npc/lucia/w.glb')}, zero: {base: f('npc/lucia/z.glb', 0)},
      text: {base: f('npc/lucia/t.glb', '10')}, half: {base: f('npc/lucia/h.glb', 1.5)}, none: {base: null}, num: 5,
      odd: {hash: 'XYZ', kind: 'Cast <b>', base: {web: {file: 'npc/lucia/odd.glb', bytes: 3}, hd: {file: 'npc/hd/jason/odd.glb', bytes: 3}},
        hair: {web: {file: 'npc/jason/odd_hair.glb', bytes: 3}}, layers: {short: '22222222', bbbbbbbbbbbbbbbb: 'XYZ', cccccccccccccccc: '33333333'},
        skin: ['upper', 'toString', 'upper', 'constructor', 5]}});
    const m2 = R(j, 'lucia'), o = m2.get('odd');
    check([...m2.keys()].join() === 'vicki,bald,broken,odd', 'readNpc: bad ids, files outside the look\'s own folder, sizes that are not whole numbers: left out',
      [...m2.keys()]);
    check(o && o.hash === '' && o.kind === '' && o.base.hd === null && o.hair === null && JSON.stringify(o.layers) === '{"cccccccccccccccc":"33333333"}'
      && JSON.stringify(o.skin) === '["upper"]', 'readNpc: odd fields cleaned (no hash, no kind, files of another folder, hex pairs only, upper once, no toString)', JSON.stringify(o));
    check(R(Object.assign(NPC('lucia'), {format: 'astra-npc3d/2'}), 'lucia') === null && R(NPC('jason'), 'lucia') === null && R(null, 'lucia') === null
      && R(Object.assign(NPC('lucia'), {looks: []}), 'lucia') === null && R({format: 'astra-npc3d/1', who: 'lucia'}, 'lucia') === null,
    'readNpc: another format, another character, no looks: not an index (null)');
    const lots = {format: 'astra-npc3d/1', who: 'jason', looks: {}};
    for (let i = 0; i < 4010; i++) lots.looks['p' + i] = {base: {web: {file: `npc/jason/p${i}.glb`, bytes: 1}}};
    check(R(lots, 'jason').size === 4000, 'readNpc: at most 4,000 looks a character');
  }

  // 2. charFor and underSkin: the swap decision
  {
    const {T} = page(), {read, charFor, underSkin} = T._npc;
    const idx = INDEX('lucia'), m = read(NPC('lucia'), 'lucia'), C = charFor(idx, m.get('vicki'), 'vicki');
    check(C && C.base.web.file === 'npc/lucia/vicki.n1.glb' && C.base.hd.file === 'npc/hd/lucia/vicki.n1.glb' && C.hair.web.file === 'npc/lucia/vicki_hair.glb'
      && JSON.stringify(C.layers) === '{"bbbbbbbbbbbbbbbb":"22222222"}' && C.items === idx.items && C.npc === 'vicki',
    'charFor: the look\'s base, hd base, hair and mesh layers in place; the clothes stay the player\'s');
    check(idx.base.web.file === 'body_lucia.glb' && idx.hair.web.file === 'hair_lucia.glb', 'charFor: the player\'s own index is left as it was');
    const B = charFor(idx, m.get('bald'), 'bald');
    check(B && B.hair === null && B.base.hd === null, 'charFor: a look without hair has none (never the player\'s)');
    check(charFor(idx, undefined, 'x') === null && charFor(idx, {base: {}}, 'x') === null && charFor(null, m.get('vicki'), 'vicki') === null, 'charFor: no look, no model: null');
    const g = idx.items;
    check(underSkin(C, g[ITEM.skin]) && !underSkin(C, g[ITEM.top]) && !underSkin(B, g[ITEM.skin]) && !underSkin(idx, g[ITEM.skin]) && !underSkin(C, null)
      && underSkin(C, {slot: 'body lower'}) && !underSkin(charFor(idx, Object.assign({}, m.get('vicki'), {skin: ['lower']}), 'v'), g[ITEM.skin]),
    'underSkin: a body skin piece is left out only under a look with that whole skin');
  }

  // 3. setLook without opts: exactly as before (no look index asked); with {npc}: that look's base, layers and hair
  {
    const P = page(), {st, host, v} = P.mount();
    const r0 = await st.setLook('lucia', [{item: ITEM.top}]);
    check(r0.ok && r0.npc === false && v().loads.map(x => x.file).join() === 'body_lucia.glb' && JSON.stringify(v().loads[0].layers) === '{"aaaaaaaaaaaaaaaa":"11111111"}'
      && JSON.stringify(P.slots(v())) === JSON.stringify({[ITEM.top]: 'lucia_top.glb', 'base-hair': 'hair_lucia.glb'}) && !P.net.calls.some(c => c.startsWith('npc/')),
    'without opts: the player\'s body, mesh layers and hair, no request for the looks of other people', JSON.stringify({r0, slots: P.slots(v()), calls: P.net.calls}));
    check(ready(host).length === 1 && ready(host)[0].npc === false && Array.isArray(ready(host)[0].underSkin), "'ready' says npc false");
    check(P.T.hasNpc('lucia', 'vicki') === null && P.T.npcInfo('lucia', 'vicki') === null, 'hasNpc / npcInfo: null while that character\'s looks are not loaded');
    const r1 = await st.setLook('lucia', [{item: ITEM.top}], {npc: 'vicki'});
    const last = v().loads[v().loads.length - 1];
    check(r1.ok && r1.npc === true && last.file === 'npc/lucia/vicki.n1.glb' && JSON.stringify(last.layers) === '{"bbbbbbbbbbbbbbbb":"22222222"}'
      && JSON.stringify(P.slots(v())) === JSON.stringify({[ITEM.top]: 'lucia_top.glb', 'base-hair': 'npc/lucia/vicki_hair.glb'}),
    'npc vicki: her base with her own mesh layers, her hair in place of the player\'s, the clothes on her', JSON.stringify({r1, last, slots: P.slots(v())}));
    check(ready(host).length === 2 && ready(host)[1].npc === true, "'ready' says npc true");
    check(P.asked('npc/lucia') === 1 && P.asked('file/npc/lucia/vicki.n1.glb') === 1 && P.asked('file/npc/lucia/vicki_hair.glb') === 1,
      'the looks of Lucia asked once, then the look\'s base and hair files', P.net.calls);
    check(P.T.hasNpc('lucia', 'vicki') === true && P.T.hasNpc('lucia', 'nobody') === false && P.T.hasNpc('jason', 'vicki') === null
      && JSON.stringify(P.T.npcInfo('lucia', 'vicki')) === '{"hash":"13ee48c8","kind":"cast"}' && P.T.npcInfo('lucia', 'nobody') === null,
    'hasNpc / npcInfo answer at once from the loaded looks');
    const r2 = await st.setLook('lucia', [{item: ITEM.strand}, {item: ITEM.top}], {npc: 'vicki'});
    check(r2.ok && r2.npc && JSON.stringify(P.slots(v())) === JSON.stringify({[ITEM.top]: 'lucia_top.glb', [ITEM.strand]: 'lucia_strand.glb'}),
      'a strand hair piece worn replaces the look\'s own hair', JSON.stringify(P.slots(v())));
    const r3 = await st.setLook('lucia', [{item: ITEM.skin}, {item: ITEM.top}], {npc: 'vicki'});
    check(r3.ok && JSON.stringify(r3.underSkin) === JSON.stringify([ITEM.skin]) && !r3.missing.length && JSON.stringify(r3.shown) === JSON.stringify([ITEM.top])
      && !P.slots(v())[ITEM.skin], 'a body skin piece under the look\'s own whole skin: not drawn, listed in underSkin, not missing', JSON.stringify(r3));
    const r4 = await st.setLook('lucia', [{item: ITEM.skin}], {npc: 'bald'});
    check(r4.ok && r4.npc && v().loads[v().loads.length - 1].file === 'npc/lucia/bald.n1.glb' && JSON.stringify(P.slots(v())) === JSON.stringify({[ITEM.skin]: 'lucia_skinup.glb'})
      && !r4.underSkin.length, 'a look without hair: no hair at all (never the player\'s); its body skin piece is drawn (no whole skin of its own)', JSON.stringify(P.slots(v())));
    const r5 = await st.setLook('lucia', [{item: ITEM.top}], {npc: 'nobody'});
    check(r5.ok && r5.npc === false && v().loads[v().loads.length - 1].file === 'body_lucia.glb' && P.slots(v())['base-hair'] === 'hair_lucia.glb' && P.asked('npc/lucia') === 1,
      'an unknown look: the player\'s own model and hair, npc false; the looks are not asked again', JSON.stringify({r5, calls: P.asked('npc/lucia')}));
    const n = v().loads.length;
    await st.setLook('lucia', [{item: ITEM.top}], {npc: 'Bad Id!'});
    await st.setLook('lucia', [{item: ITEM.top}], {npc: 5});
    check(v().loads.length === n && P.asked('npc/lucia') === 1, 'an id that is not one, or not text: the player\'s own (already on show, nothing loaded again)');
    const r6 = await st.setLook('jason', [], {npc: 'vicki'});
    check(r6.ok && r6.npc && v().loads[v().loads.length - 1].file === 'npc/jason/vicki.n1.glb' && P.asked('npc/jason') === 1, 'Jason\'s looks are his own (npc/jason)');
    st.dispose();
  }

  // 4. the stage's tier: 'face' and Sharp take the look's hd base; redraws (Sharp, hidden hair) keep the look
  {
    const P = page(), {st, v} = P.mount({tier: 'face'});
    await st.setLook('lucia', [{item: ITEM.strand}], {npc: 'vicki'});
    check(v().loads[v().loads.length - 1].file === 'npc/hd/lucia/vicki.n1.glb', 'tier face: the look\'s hd base');
    st.hide([ITEM.strand]);
    check(await P.until(() => P.slots(v())['base-hair'] === 'npc/lucia/vicki_hair.glb'), 'the worn hair hidden: the look\'s own hair comes back, not the player\'s',
      JSON.stringify(P.slots(v())));
    st.dispose();
    const Q = page(), q = Q.mount();
    await q.st.setLook('lucia', [], {npc: 'vicki'});
    const n = q.v().loads.length;
    q.st.set({quality: 'sharp'});
    check(await Q.until(() => q.v().loads.length > n && q.v().loads[q.v().loads.length - 1].state === 'done') && q.v().loads[q.v().loads.length - 1].file === 'npc/hd/lucia/vicki.n1.glb',
      'View settings, Sharp: the look is drawn again with its hd base', JSON.stringify(q.v().loads));
    q.st.dispose();
  }

  // 5. the latest call wins: the look's body still loading, the player's own asked for: the player's own is left on show
  {
    const P = page(), {st, v} = P.mount();
    await st.setLook('lucia', []);
    let open; P.gates.set('npc/lucia/vicki.n1.glb', new Promise(r => { open = r; }));
    const p1 = st.setLook('lucia', [], {npc: 'vicki'});
    check(await P.until(() => v().loads.some(x => x.file === 'npc/lucia/vicki.n1.glb')), 'the look\'s body is loading');
    const p2 = st.setLook('lucia', [{item: ITEM.top}]);
    await wait(30); open();
    const [r1, r2] = await Promise.all([p1, p2]);
    check(r1.reason === 'stale' && r2.ok && r2.npc === false && v().base.root.file === 'body_lucia.glb' && P.slots(v())['base-hair'] === 'hair_lucia.glb',
      'the look, then the player\'s own quickly: the player\'s body and hair end on show', JSON.stringify({r1: r1.reason, r2: r2.npc, base: v().base.root.file, slots: P.slots(v())}));
    const p3 = st.setLook('lucia', []), p4 = st.setLook('lucia', [], {npc: 'vicki'});
    const [r3, r4] = await Promise.all([p3, p4]);
    check(r3.reason === 'stale' && r4.ok && r4.npc && v().base.root.file === 'npc/lucia/vicki.n1.glb', 'and the other way round: the look ends on show');
    st.dispose();
  }

  // 6. a look whose body can't be had: the player's own (npc false), the stage stays; not tried again for a minute
  for (const how of ['file', 'parse']) {
    const P = page(), {st, host, v} = P.mount();
    if (how === 'file') P.S.bad.add('file/npc/lucia/broken.n1.glb'.slice(5)); else P.S.bad.add('npc/lucia/broken.n1.glb#parse');
    const r = await st.setLook('lucia', [{item: ITEM.top}], {npc: 'broken'});
    check(r.ok && r.npc === false && v().base && v().base.root.file === 'body_lucia.glb' && P.slots(v())['base-hair'] === 'hair_lucia.glb' && !failed(host).length && !st.failed
      && ready(host).length === 1 && ready(host)[0].npc === false,
    `a look whose body is broken (${how}): the player's own model and hair, npc false, the stage stays`, JSON.stringify({r, loads: v().loads, failed: failed(host).length}));
    const n = P.asked('file/npc/lucia/broken.n1.glb'), m = v().loads.length;
    const r2 = await st.setLook('lucia', [{item: ITEM.top}], {npc: 'broken'});
    check(r2.ok && r2.npc === false && P.asked('file/npc/lucia/broken.n1.glb') === n && v().loads.length === m, 'asked again within the minute: not tried, nothing loaded');
    const r3 = await st.setLook('lucia', [{item: ITEM.top}], {npc: 'vicki'});
    check(r3.ok && r3.npc === true, 'another look still comes');
    st.dispose();
  }

  // 7. the looks can't be had: the player's own; none on the site: kept (hasNpc false); offline or odd: asked again (null)
  for (const [how, kept] of [['none', true], ['offline', false], ['odd', false]]) {
    const P = page({npc: how}), {st, host, v} = P.mount();
    const r = await st.setLook('lucia', [{item: ITEM.top}], {npc: 'vicki'});
    await st.setLook('lucia', [{item: ITEM.top}], {npc: 'vicki'});
    check(r.ok && r.npc === false && v().base.root.file === 'body_lucia.glb' && !failed(host).length && P.asked('npc/lucia') === (kept ? 1 : 2)
      && P.T.hasNpc('lucia', 'vicki') === (kept ? false : null),
    `the looks ${how === 'none' ? 'not on the site' : how === 'odd' ? 'in another format' : 'offline'}: the player's own, the stage stays; ${kept ? 'not asked again' : 'asked again'}`,
    JSON.stringify({r: r.npc, asked: P.asked('npc/lucia'), has: P.T.hasNpc('lucia', 'vicki')}));
    const m = await P.T.npcLooks('lucia');
    check(m instanceof P.sb.Map && m.size === 0, 'npcLooks: an empty Map then');
    st.dispose();
  }

  // 8. create() passes the look through; npcLooks, its own Map each time; nothing asked while the switch is off
  {
    const P = page(), c = P.T.create({pose: 'rest'}), host = P.el();
    c.mount(host);
    const r = await c.setLook('lucia', [], {npc: 'vicki'});
    check(r.ok && r.npc === true, 'create(): setLook(who, pieces, {npc}) reaches the stage');
    const m = await P.T.npcLooks('lucia');
    check(m.size === 3 && JSON.stringify(m.get('vicki')) === '{"hash":"13ee48c8","kind":"cast"}' && m.has('bald') && !m.has('nobody') && P.asked('npc/lucia') === 1,
      'npcLooks: id -> {hash, kind}, from the looks already loaded', JSON.stringify([...m]));
    m.delete('vicki');
    check(P.T.hasNpc('lucia', 'vicki') === true && (await P.T.npcLooks('lucia')).has('vicki'), 'npcLooks: a Map of its own each time (changing it changes nothing here)');
    c.dispose();
    const Q = page();
    Q.T.setEnabled(false);
    const off = await Q.T.npcLooks('lucia'), bad = await Q.T.npcLooks('michael');
    check(off.size === 0 && bad.size === 0 && !Q.net.calls.length, 'npcLooks with the switch off (or another name): an empty Map, nothing asked');
    Q.T.setEnabled(true);
    check((await Q.T.npcLooks('jason')).size === 3 && Q.asked('npc/jason') === 1 && Q.T.hasNpc('jason', 'bald') === true, 'npcLooks loads a character\'s looks once');
  }

  // 9. faces: faceUrl answers at once (the URL when the picture is here, else '' and the download starts), 'stage3d-faces' on
  // window when pictures came; face() is the same answer as a Promise. A blob: URL of this page, only while the switch is on
  {
    const P = page({faces: {'13ee48c8': 'ok', '0000abcd': 'ok', 'aaaaaaa1': 'offline'}}), T = P.T;
    check(T.faceUrl('13ee48c8') === '' && P.T._npc.FACE.batch > 0, "faceUrl: '' at once while the picture is on its way (asking starts it)");
    const u1 = await T.face('13ee48c8');
    check(/^blob:test\/\d+\/13ee48c8$/.test(u1) && P.asked('face/13ee48c8') === 1, 'face(): the picture as a blob: URL', u1);
    check(T.faceUrl('13ee48c8') === u1 && T.faceUrl('0x13EE48C8') === u1 && await T.face('13ee48c8') === u1 && P.asked('face/13ee48c8') === 1,
      'then faceUrl gives it at once (0x and capitals too), no request again');
    const told = () => P.said.filter(e => e.type === 'stage3d-faces').map(e => e.detail.hashes.join());
    check(await P.until(() => told().length === 1) && told()[0] === '13ee48c8', "'stage3d-faces' {hashes} on window: the page draws its cards again", told());
    T.faceUrl('0000abcd'); T.faceUrl('ffffffff');
    await T.face('0000abcd'); await T.face('ffffffff');
    await P.until(() => told().length === 2);
    await wait(200);
    check(told().length === 2 && told()[1] === '0000abcd', 'pictures that came at about the same time: one event; none for a face that has no picture', told());
    check(T.faceUrl('ffffffff') === '' && await T.face('ffffffff') === '' && P.asked('face/ffffffff') === 1, "a face not on the site's list: '', not asked again");
    T._npc.FACE.again = 40;
    check(await T.face('aaaaaaa1') === '' && T.faceUrl('aaaaaaa1') === '' && await T.face('aaaaaaa1') === '' && P.asked('face/aaaaaaa1') === 1, "trouble: '', not asked again at once");
    await wait(80);
    await T.face('aaaaaaa1');
    check(P.asked('face/aaaaaaa1') === 2, 'trouble: asked again after a while (FACE.again)');
    const n = P.net.calls.length;
    check(T.faceUrl('xyz') === '' && T.faceUrl('') === '' && T.faceUrl(null) === '' && T.faceUrl('13ee48c') === '' && await T.face('xyz') === '' && P.net.calls.length === n,
      "not a hash: '', nothing asked");
    T.setEnabled(false);
    check(T.faceUrl('13ee48c8') === '' && T.faceUrl('0000beef') === '' && await T.face('0000beef') === '' && P.net.calls.length === n,
      "the switch off: '' (even for a picture already here), nothing asked");
    T.setEnabled(true);
    check(T.faceUrl('13ee48c8') === u1, 'the switch on again: the picture kept');
    check(T.thumbImg(u1).includes(`src="${u1}"`), "a face URL works with thumbImg (the page's markup for blob: pictures)");
  }
  {
    const hs = Array.from({length: 6}, (_, i) => 'f000000' + i), P = page({faces: Object.fromEntries(hs.map(h => [h, 'ok']))}), T = P.T;
    for (const h of hs) P.net.hold.set('face/' + h, []);
    T._npc.FACE.wait = 3;
    const got = {};
    hs.forEach(h => T.face(h).then(u => { got[h] = u; }));
    await P.until(() => P.net.open === 2);
    await wait(20);
    const first = P.net.calls.filter(c => c.startsWith('face/'));
    check(P.net.open === 2 && first.join() === 'face/f0000000,face/f0000001', 'faces: two at a time', first);
    check(got.f0000002 === '' && Object.keys(got).length === 1 && T.faceUrl('f0000003') === '', "faces: past FACE.wait waiting, the oldest waiting is dropped ('')", JSON.stringify(got));
    for (const h of hs) for (const go of P.net.hold.get('face/' + h).splice(0)) go();            // the first two answer
    const order = () => P.net.calls.filter(c => c.startsWith('face/'));
    await until(() => order().length >= 4);
    check(order().slice(2, 4).join() === 'face/f0000005,face/f0000004' && P.net.most <= 2, 'faces: then the newest asked first (the cards on screen now)', order());
    const held = [...P.net.hold.values()].flat();
    P.net.hold.clear();                                                                            // from now on every face answers
    held.forEach(go => go());
    await until(() => Object.keys(got).length === 6);
    check(Object.keys(got).length === 6 && hs.filter(h => h !== 'f0000002').every(h => /^blob:/.test(got[h])) && P.net.most <= 2,
      'faces: the others come, never more than two at a time', JSON.stringify(got));
    check(T.faceUrl('f0000002') === '' && /^blob:/.test(await T.face('f0000002')) && P.asked('face/f0000002') === 1 && /^blob:/.test(T.faceUrl('f0000002')),
      'faces: the one dropped is asked again when drawn again');
  }
  {
    const P = page({faces: {'13ee48c8': 'ok'}}), T = P.T;
    await T.npcLooks('lucia');
    const u = await T.face('13ee48c8');
    T.forget();
    check(T.hasNpc('lucia', 'vicki') === null && /^blob:/.test(u) && T.faceUrl('13ee48c8') === '' && /^blob:/.test(await T.face('13ee48c8')) && P.asked('face/13ee48c8') === 2,
      'forget(): the looks and faces are asked again');
  }

  // 10. 2.1.3 another person's look on the player's own skeleton, and the hair colour (the real three.js, a made-up look)
  {
    const THREE = await import(require('node:url').pathToFileURL(path.join(here, 'vendor', 'three', 'build', 'three.module.min.js')).href);
    const {T} = page(), K = T._bones;
    check(K && ['glbJson', 'skeletonFrom', 'rebind', 'npcBones', 'restWorld', 'toneHair', 'toneOf'].every(k => typeof K[k] === 'function'), 'the skeleton and hair colour rules are there (_bones)');
    // a GLB's JSON chunk: read; anything else: null
    const glb = j => { const s = Buffer.from(JSON.stringify(j)), pad = Buffer.alloc((4 - s.length % 4) % 4, 0x20), body = Buffer.concat([s, pad]), h = Buffer.alloc(20);
      h.write('glTF', 0, 'latin1'); h.writeUInt32LE(2, 4); h.writeUInt32LE(20 + body.length, 8); h.writeUInt32LE(body.length, 12); h.write('JSON', 16, 'latin1');
      const b = Buffer.concat([h, body]); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); };
    const P = {nodes: [{name: 'player_story000_00', children: [1]}, {name: 'SKEL_ROOT', translation: [0, -0.03, 0], children: [2]}, {name: 'SKEL_Pelvis', children: [3, 5]},
      {name: 'SKEL_Spine', translation: [0, 0.3, 0], children: [4]}, {name: 'SKEL_Head', translation: [0, 0.33, 0]}, {name: 'SKEL_L_UpperArm', translation: [0.2, 0.25, 0]}],
    skins: [{joints: [1, 2, 3, 4, 5]}]};
    check(JSON.stringify(K.glbJson(glb(P))) === JSON.stringify(P) && K.glbJson(new ArrayBuffer(8)) === null && K.glbJson(glb({nodes: []})) === null && K.glbJson('x') === null,
      'glbJson: a GLB\'s node tree and skins; not a GLB, or one without skins: null');
    const sk = K.skeletonFrom(THREE, P);
    sk.holder.updateMatrixWorld(true);
    const wp = b => b.getWorldPosition(new THREE.Vector3()).toArray().map(x => Math.round(x * 1000) / 1000).join();
    check(sk && sk.bones.size === 5 && sk.bones.get('SKEL_Head').isBone && wp(sk.bones.get('SKEL_Head')) === '0,0.6,0' && sk.holder.children[0].name === 'player_story000_00' && !sk.holder.children[0].isBone,
      'skeletonFrom: the player\'s bones from its file, the node above them a plain group', sk && [...sk.bones.keys()].join());
    // a made-up look like Arnica: a child-sized first skeleton (head bone at -0.10) and an adult copy (SKEL_Head.1 ...); its body skin
    // shaped for the player's body but bound to the child's bones (bind = rest), its teeth made for the child's head, its eyes on the copy
    const N = {nodes: [{name: 'cs_x', children: [1, 6]}, {name: 'SKEL_ROOT', translation: [0, -0.45, 0], children: [2]}, {name: 'SKEL_Pelvis', children: [3, 5]},
      {name: 'SKEL_Spine', translation: [0, 0.17, 0], children: [4]}, {name: 'SKEL_Head', translation: [0, 0.18, 0]}, {name: 'SKEL_L_UpperArm', translation: [0.11, 0.14, 0]},
      {name: 'SKEL_ROOT.1', translation: [0, -0.03, 0], children: [7]}, {name: 'SKEL_Pelvis.1', children: [8]}, {name: 'SKEL_Spine.1', translation: [0, 0.3, 0], children: [9]},
      {name: 'SKEL_Head.1', translation: [0, 0.33, 0]}, {name: 'body', mesh: 0, skin: 0}, {name: 'teeth', mesh: 1, skin: 0}, {name: 'eyes', mesh: 2, skin: 0}],
    skins: [{joints: [1, 2, 3, 4, 5, 6, 7, 8, 9]}]};
    const look = (nodes, meshes) => {
      const root = new THREE.Group(), made = nodes.map(x => { const o = x.mesh != null ? null : /^SKEL_/.test(x.name) ? new THREE.Bone() : new THREE.Group();
        if (o) { o.name = THREE.PropertyBinding.sanitizeNodeName(x.name); if (x.translation) o.position.fromArray(x.translation); } return o; });
      nodes.forEach((x, i) => { for (const c of x.children || []) made[i].add(made[c]); });
      root.add(made[0]); root.updateMatrixWorld(true);
      const bones = [1, 2, 3, 4, 5, 6, 7, 8, 9].map(i => made[i]).filter(Boolean), out = [];
      for (const [name, pts] of meshes) {   // pts: [[x, y, z, joint]]
        const g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.Float32BufferAttribute(pts.flatMap(p => p.slice(0, 3)), 3));
        g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(pts.flatMap(p => [p[3], 0, 0, 0]), 4));
        g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(pts.flatMap(() => [1, 0, 0, 0]), 4));
        const m = new THREE.SkinnedMesh(g, new THREE.MeshBasicMaterial());
        m.name = name; root.add(m); m.updateMatrixWorld(true);
        m.bind(new THREE.Skeleton(bones, bones.map(b => b.matrixWorld.clone().invert())), m.matrixWorld);
        out.push(m);
      }
      const map = new Map(), rest = new Map();
      root.traverse(o => { if (o.isBone && !map.has(o.name)) { map.set(o.name, o); rest.set(o.name, [o.position.clone(), o.quaternion.clone(), o.scale.clone()]); } });
      return {v: {base: {root, bones: map, rest}}, meshes: out};
    };
    const skinned = (m, i) => { m.updateMatrixWorld(true); const p = new THREE.Vector3().fromBufferAttribute(m.geometry.getAttribute('position'), i); m.applyBoneTransform(i, p); return p.applyMatrix4(m.matrixWorld); };
    const body = Array.from({length: 30}, () => [[0, 0.65, 0.05, 3], [0.45, 0.2, 0, 4], [0.1, -0.05, 0, 1]]).flat();
    const A = look(N.nodes, [['body', body], ['teeth', [[0, -0.08, 0.06, 3]]], ['eyes', [[0, 0.62, 0.05, 8]]]]), [mb, mt, me] = A.meshes;
    const before = [0, 1, 2].map(i => skinned(mb, i)), eyes0 = skinned(me, 0);
    const fit = K.npcBones(THREE, A.v, P, N), B = A.v.base;
    B.root.updateMatrixWorld(true);
    check(fit && fit.bones === B.bones && wp(B.bones.get('SKEL_Head')) === '0,0.6,0' && B.bones.size === 5 && B.rest.size === 5,
      'npcBones: the look is now on the player\'s skeleton (its head bone where the player\'s is), the body\'s bones and rest are the player\'s', fit && wp(B.bones.get('SKEL_Head')));
    check([0, 1, 2].every(i => skinned(mb, i).distanceTo(before[i]) < 1e-5) && skinned(me, 0).distanceTo(eyes0) < 1e-5,
      'npcBones: the body skin and the eyes are drawn exactly where they were (the picture at rest kept)', [0, 1, 2].map(i => skinned(mb, i).toArray().join()).join(' | '));
    check(mb.skeleton.bones.every(b => [...B.bones.values()].includes(b)) && mt.skeleton.bones.every(b => [...B.bones.values()].includes(b)) && me.skeleton.bones[8] === B.bones.get('SKEL_Head'),
      'npcBones: every joint takes the player\'s bone of its name (a copy\'s ".1" left off)');
    const teeth = skinned(mt, 0);
    check(Math.abs(teeth.y - 0.62) < 1e-4 && Math.abs(teeth.z - 0.06) < 1e-4, 'npcBones: the teeth, made for the child\'s head, come to the player\'s head', teeth.toArray().join());
    check(!B.root.getObjectByName('cs_x') && B.root.getObjectByName('s3d-player-bones'), 'npcBones: the look\'s own skeleton, used by no mesh now, has left the scene');
    // the relaxed arm turns the body around the player's shoulder now (the arm's point stays the same distance from it)
    const arm = B.bones.get('SKEL_L_UpperArm'), pivot = arm.getWorldPosition(new THREE.Vector3()), d0 = skinned(mb, 1).distanceTo(pivot);
    arm.quaternion.setFromAxisAngle(new THREE.Vector3(0, 0, 1), -1.1); B.root.updateMatrixWorld(true);
    check(Math.abs(skinned(mb, 1).distanceTo(pivot) - d0) < 1e-5 && skinned(mb, 1).distanceTo(before[1]) > 0.1, 'npcBones: a turned arm turns the body\'s arm around the player\'s shoulder');
    // restWorld: a posed bone's rest place (for the look's own hair, put on after the pose)
    const rw = new THREE.Vector3().setFromMatrixPosition(K.restWorld(THREE, B, B.bones.get('SKEL_L_UpperArm')));
    check(rw.distanceTo(new THREE.Vector3(0.2, 0.22, 0)) < 1e-6, 'restWorld: the rest place of a posed bone', rw.toArray().join());
    // clothes made for the player's skeleton share its bones now (viewer3d bindToBase: the same rest within 1 mm)
    const same = (a, b) => a.position.distanceTo(b.position) < 1e-3 && a.scale.distanceTo(b.scale) < 1e-3 && Math.abs(a.quaternion.dot(b.quaternion)) > 0.99999;
    const garment = K.skeletonFrom(THREE, P).bones, restOf = n => { const r = B.rest.get(n); return r && {position: r[0], quaternion: r[1], scale: r[2]}; };
    check(['SKEL_ROOT', 'SKEL_Pelvis', 'SKEL_Spine', 'SKEL_Head', 'SKEL_L_UpperArm'].every(n => restOf(n) && same(restOf(n), garment.get(n)) && B.bones.get(n).parent.name === garment.get(n).parent.name),
      'npcBones: the clothes\' bones (the player\'s) have the body\'s rest and parents, so they are shared, not copied 42 cm too low');
    // a look on the player's skeleton already (Vicki): nothing changes; a monster on its own build: left as it is
    const V = {nodes: P.nodes.map(x => Object.assign({}, x, {children: x.children ? x.children.slice() : undefined})).concat([{name: 'body', mesh: 0, skin: 0}]), skins: P.skins};
    const vk = look([{name: 'cs_v', children: [1]}, ...V.nodes.slice(1)], [['body', [[0, 0.65, 0.05, 3], [0.45, 0.2, 0, 4]]]]), vb = vk.meshes[0].skeleton.bones.slice();
    check(K.npcBones(THREE, vk.v, P, V) === null && vk.meshes[0].skeleton.bones.every((b, i) => b === vb[i]) && vk.v.base.root.getObjectByName('cs_v') && !vk.v.base.root.getObjectByName('s3d-player-bones'),
      'npcBones: a look on the player\'s skeleton already: left exactly as it is');
    const M = {nodes: [{name: 'cs_m', children: [1]}, {name: 'SKEL_ROOT', translation: [0, -0.03, 0], children: [2]}, {name: 'SKEL_Pelvis', children: [3, 5]},
      {name: 'SKEL_Spine', translation: [0, 0.8, 0], children: [4]}, {name: 'SKEL_Head', translation: [0, 0.9, 0]}, {name: 'SKEL_L_UpperArm', translation: [0.5, 0.6, 0]},
      {name: 'body', mesh: 0, skin: 0}], skins: [{joints: [1, 2, 3, 4, 5]}]};
    const mo = look(M.nodes, [['body', Array.from({length: 20}, () => [[0, 1.72, 0.05, 3], [0.55, 0.6, 0, 4], [0.1, 0, 0, 1]]).flat()]]), mob = mo.meshes[0].skeleton.bones.slice();
    check(K.npcBones(THREE, mo.v, P, M) === null && mo.meshes[0].skeleton.bones.every((b, i) => b === mob[i]), 'npcBones: a monster whose body fits its own bigger skeleton: left as it is');
    // the hair colour: strands (viewer3d's LineSegments2: a colour per segment end) take the tone, their light and dark kept; the tip
    // tone along the strand's outer half; brows keep theirs; no tone: the file's own again; hair drawn as a mesh is named
    const strands = (name, cols, pos) => ({name, isLineSegments2: true, userData: {}, geometry: {attributes: {instanceColorStart: {data: {array: Float32Array.from(cols), needsUpdate: false}},
      instanceStart: {data: {array: Float32Array.from(pos)}}}}});
    const pos = [0, 0, 0, 0, -1, 0, 0, -1, 0, 0, -2, 0, 5, 0, 0, 5, -1, 0];        // one strand of two segments, then a strand of one
    const own = [0.02, 0.02, 0.02, 0.04, 0.04, 0.04, 0.04, 0.04, 0.04, 0.06, 0.06, 0.06, 0.03, 0.03, 0.03, 0.05, 0.05, 0.05];
    const hair = strands('hair_0', own, pos), brows = strands('brows_1', own, pos), tree = kids => ({traverse(fn) { kids.forEach(fn); }});
    const r1 = K.toneHair(THREE, tree([hair, brows]), K.toneOf(['#ff0000', null])), a = hair.geometry.attributes.instanceColorStart.data;
    const lum = (x, i) => 0.2126 * x[i] + 0.7152 * x[i + 1] + 0.0722 * x[i + 2];
    check(r1.strands === 1 && !r1.mesh && a.needsUpdate && a.array[0] > 0 && a.array[1] < 1e-6 && a.array[2] < 1e-6 && Math.abs(lum(a.array, 9) / lum(a.array, 0) - 3) < 1e-4
      && brows.geometry.attributes.instanceColorStart.data.array.every((x, i) => x === Float32Array.from(own)[i]), 'toneHair: the strands red, each point as light or dark against the others as before; the brows as they were', Array.from(a.array).join());
    K.toneHair(THREE, tree([hair]), K.toneOf(['#000000', '#ffffff']));
    check(a.array[0] === 0 && a.array[9] > 0 && a.array[15] > 0 && a.array[12] === 0, 'toneHair: root and tip: the root tone at a strand\'s start, the tip tone at its end (each strand on its own)', Array.from(a.array).join());
    K.toneHair(THREE, tree([hair]), null);
    check(Array.from(a.array).every((x, i) => x === Float32Array.from(own)[i]), 'toneHair: no tone: the file\'s own colours again');
    check(K.toneHair(THREE, tree([{name: 'hair', isMesh: true, userData: {}}]), K.toneOf(['#ff0000', null])).mesh === true && K.toneOf(['red']) === null && JSON.stringify(K.toneOf(['#AABBCC', 'x'])) === '["#aabbcc",null]',
      'toneHair: hair drawn as a mesh is named (mesh), never coloured; toneOf takes #rrggbb only');
  }
  // the tones reach the stage and its redraws keep them
  {
    const P = page(), {st, v} = P.mount();
    const r = await st.setLook('lucia', [{item: ITEM.top}], {tones: {hair: ['#7d3f22', null], beard: 'x'}});
    check(r.ok && Array.isArray(r.toned) && Array.isArray(r.untoned) && JSON.stringify(st.look.tones) === JSON.stringify({hair: ['#7d3f22', null], beard: null}),
      'setLook keeps the hair colour with the look (a beard that is no colour: none)', JSON.stringify(st.look.tones));
    const n = v().loads.length;
    st.set({quality: 'sharp'});
    check(await P.until(() => v().loads.length > n) && JSON.stringify(st.look.tones) === JSON.stringify({hair: ['#7d3f22', null], beard: null}), 'a redraw (Sharp) keeps the hair colour');
    st.dispose();
  }

  // 11. 2.1.11 NPC clothes on the figure (ui/npcwear-art.js, tools/gen_npcwear_art.py): the owner, 2026-12-19, "make the 3D like
  // of the jeans on him". A piece Save Garage's index has no entry for is drawn with the first item named for it that the index has
  {
    const ART = {format: 'astra-npcwear-art/1', d3: {jason: {
      c3eec7e4: {use: ['0000ffff', '0000aaaa', '0000bbbb'], tint: [110, 134, 177], same: false},   // a stand-in: the first one missing, the next taken
      '4928ba55': {use: ['0000bbbb'], tint: [21, 36, 44], same: true},                            // the same model, baked colours: kept as they are
      deadbeef: {use: ['0000ffff'], tint: null, same: true},                                       // nothing of its own in the index: missing
      '0badc0de': {use: ['0000cccc'], tint: [1, 2, 3], same: true},                               // a hair item never stands in for clothes
      '00000001': {use: ['0000bbbb'], tint: null, same: false}}}, pics: {}};                       // the index's own piece wins over the list
    const ITEMS = {'0000aaaa': {src: {web: {file: 'jeans_m.glb'}}, slot: 'bottom', layer: '', hides: [], tint: [9, 9, 9], hair: false, similar: false},
      '0000bbbb': {src: {web: {file: 'jeans_print.glb'}}, slot: 'bottom', layer: '', hides: [], tint: null, hair: false, similar: false},
      '0000cccc': {src: {web: {file: 'hair_x.glb'}}, slot: 'hair', layer: '', hides: [], tint: [1, 1, 1], hair: true, similar: false}};
    const P = page({items: ITEMS, art: ART}), {st, host, v} = P.mount();
    const r = await st.setLook('jason', [{item: 'c3eec7e4'}, {item: 0x4928ba55}, {item: 'deadbeef'}, {item: '0badc0de'}, {item: ITEM.top}]);
    const s = k => v().slots.get(k) || {};
    check(r.ok && s('c3eec7e4').file === 'jeans_m.glb' && JSON.stringify(s('c3eec7e4').tint) === '[110,134,177]' && s('4928ba55').file === 'jeans_print.glb' && s('4928ba55').tint === null,
      'NPC clothes: the jeans drawn with the first item of their list the index has, in their own colour (it takes one); a baked model keeps its colours', JSON.stringify([...v().slots].map(([k, x]) => [k, x.file, x.tint])));
    check(JSON.stringify(r.similar) === JSON.stringify(['c3eec7e4']) && r.shown.includes('c3eec7e4') && r.shown.includes(0x4928ba55) && JSON.stringify(r.missing.map(m => m.item).sort()) === JSON.stringify(['0badc0de', 'deadbeef'])
      && !s('deadbeef').file && !s('0badc0de').file && ready(host).at(-1)?.similar?.includes('c3eec7e4'),
      'NPC clothes: a stand-in is named similar (result and ready), the same model is not; a piece none of whose items the index has, or only a hair one, is missing as before', JSON.stringify({similar: r.similar, missing: r.missing}));
    check(s(ITEM.top).file === 'jason_top.glb' && P.asked('file/jeans_m.glb') === 1 && !P.net.calls.some(c => /hair_x|0000ffff/.test(c)),
      'NPC clothes: the index\'s own piece is drawn as always; only the item drawn is asked for', P.net.calls);
    check(P.T.hasModel('jason', 'c3eec7e4') === true && P.T.hasModel('jason', 'deadbeef') === false && P.T.isSimilar('jason', 'c3eec7e4') === true && P.T.isSimilar('jason', '4928ba55') === false
      && JSON.stringify(P.T.look3d('jason', 'C3EEC7E4')) === '{"file":"jeans_m.glb","tint":[110,134,177]}' && P.T.hasModel('lucia', 'c3eec7e4') === null,
      'NPC clothes: hasModel, isSimilar and look3d answer for them at once (a character whose index is not here: null)');
    const N = P.T._npcWear, j = {items: ITEMS};
    check(N && N.itemOf(j, 'jason', '0000aaaa') === ITEMS['0000aaaa'] && N.itemOf(j, 'lucia', 'c3eec7e4') === null && N.itemOf(j, 'jason', 'toString') === null && N.itemOf(j, 'jason', '__proto__') === null
      && N.npcWear(j, 'jason', 'c3eec7e4').wear === '0000aaaa' && ITEMS['0000aaaa'].similar === false && JSON.stringify(ITEMS['0000aaaa'].tint) === '[9,9,9]',
      'NPC clothes: itemOf: the index\'s own entry, else the NPC rule for that character only; no inherited names; the index\'s entries are never changed');
    P.sb.NpcWearArt = {d3: {jason: {c3eec7e4: {use: ['0000aaaa'], tint: [300, 0, 0], same: 'yes'}, x: 5}}};
    check(JSON.stringify(N.npcWear(j, 'jason', 'c3eec7e4').tint) === '[9,9,9]' && N.npcWear(j, 'jason', 'c3eec7e4').similar === true && N.npcWear(j, 'jason', 'x') === null,
      'NPC clothes: a colour that is not one (300) is not used (the item\'s own), same anything but true counts as similar, an entry that is no object is nothing');
    delete P.sb.NpcWearArt;
    const r2 = await st.setLook('jason', [{item: 'c3eec7e4'}]);
    check(r2.ok && r2.missing.length === 1 && !v().slots.has('c3eec7e4'), 'NPC clothes: without ui/npcwear-art.js the piece is missing, as before');
    st.dispose();
  }
  // a plain piece (no skin) at an arm goes onto the nearest arm bone, keeping its place at rest, and follows the arm; elsewhere it stays
  {
    const THREE = await import(require('node:url').pathToFileURL(path.join(here, 'vendor', 'three', 'build', 'three.module.min.js')).href);
    const {T} = page(), K = T._bones, top = new THREE.Group(), body = new THREE.Group(), bones = new Map(), rest = new Map();
    const bone = (name, at, parent) => { const b = new THREE.Bone(); b.name = name; b.position.fromArray(at); (parent || body).add(b); bones.set(name, b); rest.set(name, [b.position.clone(), b.quaternion.clone(), b.scale.clone()]); return b; };
    const R0 = bone('SKEL_ROOT', [0, 1, 0]), sp = bone('SKEL_Spine', [0, 0.3, 0], R0), head = bone('SKEL_Head', [0, 0.35, 0], sp);
    const ua = bone('SKEL_R_UpperArm', [-0.2, 0.25, 0], sp), fa = bone('SKEL_R_Forearm', [-0.25, -0.15, 0], ua), hand = bone('SKEL_R_Hand', [-0.22, -0.14, 0], fa);
    top.add(body); top.updateMatrixWorld(true);
    const v = {root: top, base: {root: body, bones, rest}}, at = o => o.getWorldPosition(new THREE.Vector3());
    const piece = p => { const g = new THREE.Group(), m = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.02, 0.06)); g.add(m); g.position.copy(p); top.add(g); top.updateMatrixWorld(true); return g; };
    const wrist = at(hand).clone(), cuff = piece(wrist.clone().add(new THREE.Vector3(0.02, 0.01, 0))), cap = piece(at(head).clone().add(new THREE.Vector3(0, 0.1, 0)));
    const was = at(cuff.children[0]).clone(), name = K.holdRigid(THREE, v, cuff), name2 = K.holdRigid(THREE, v, cap);
    top.updateMatrixWorld(true);
    check(typeof K.holdRigid === 'function' && name === 'SKEL_R_Hand' && cuff.parent === hand && at(cuff.children[0]).distanceTo(was) < 1e-6 && name2 === '' && cap.parent === top,
      'a plain piece at the wrist goes onto the hand bone, where it was at rest; one at the head (no arm near) stays as it is', JSON.stringify({name, name2}));
    ua.quaternion.setFromAxisAngle(new THREE.Vector3(0, 0, 1), -1.1); top.updateMatrixWorld(true);       // the arm comes down
    const off = at(cuff.children[0]).clone().sub(at(hand));
    check(at(cuff.children[0]).distanceTo(was) > 0.1 && Math.abs(off.length() - was.clone().sub(wrist).length()) < 1e-6 && K.holdRigid(THREE, v, cuff) === '',
      'it follows the arm when the arm comes down (the same distance from the wrist); asked again, nothing changes', off.toArray().join());
    const sk = new THREE.SkinnedMesh(new THREE.BoxGeometry(0.05, 0.05, 0.05), new THREE.MeshBasicMaterial()), held = piece(wrist);
    held.add(sk); sk.bind(new THREE.Skeleton([hand]));
    check(K.holdRigid(THREE, v, held) === '' && held.parent === top, 'a piece with a skin is left to the viewer (bound by bone names)');
  }

  // a small piece on the skin (glasses) is never drawn deeper for a piece whose masks name its layer (stage3d-fit.js layers, opt.flat):
  // 2 cm behind its place, a pair of shooting glasses went behind the face under a T-shirt (2.1.11)
  {
    const box = {window: {}}; box.window.window = box.window;
    vm.runInNewContext(fs.readFileSync(path.join(here, 'stage3d-fit.js'), 'utf8'), box.window);
    const F = box.window.Stage3DFit, mat = () => ({}), piece = (layer, hides) => { const m = mat(); return {m, s: {layer, hides, hidden: false, root: {traverse: f => f({isMesh: true, material: m})}}}; };
    const tee = piece('aaaa0001', [['bbbb0002', 'ff']]), glasses = piece('bbbb0002', []), v = {slots: new Map([['tee', tee.s], ['glasses', glasses.s]]), base: null};
    const before = F.layers(v, {inset: 0.02, most: 0.04}), after = F.layers(v, {inset: 0.02, most: 0.04, flat: k => k === 'glasses'});
    check(F && before.get(glasses.m) === 0.02 && !after.has(glasses.m) && !before.has(tee.m) && !after.has(tee.m),
      'layers: a piece another one covers is drawn 2 cm deeper, except one on the skin (opt.flat: glasses stay in front of the face)', JSON.stringify([before.get(glasses.m), after.get(glasses.m)]));
    const src = fs.readFileSync(path.join(here, 'stage3d.js'), 'utf8');
    check(/F\.layers\(v, Object\.assign\(\{\}, DEPTH, \{flat: k => ON_SKIN\.has\(this\.slotOf\(k\)\)\}\)\)/.test(src) && /const ON_SKIN = new Set\(\['accessory', 'neck', 'bracelet', 'watch'\]\)/.test(src),
      'the stage keeps glasses, earrings, rings, chains, bracelets and watches in front (ON_SKIN)');
  }

  console.log(`${ok} of ${ok + bad} passed`);
  process.exitCode = bad ? 1 : 0;
})().catch(e => { console.error(e); process.exitCode = 1; });
