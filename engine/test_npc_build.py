"""Bella and Build from IDs (Characters and the Look builder, Trial, editor 2.1.3: engine/npc_ids.py, the look 'npc' of
characters.py, Bella in new_looks_data.py from tools/gen_new_looks.py MIC). Uses about 20 real saves of this PC, newest first (the
editor's decrypted downloads under ~/GTA6SaveEditor/consoles and the copies in ~/Documents/GTA VI Saves; a .secrets folder and
config.json are never opened), READ ONLY: every edit is made in memory, nothing is written back or sent, no PS5 is contacted.

  A  Bella's card, put in the editor's own way (Prepare's money.patch with the Characters row, the own look kept first as app.py
     keeps it): it reads as Bella, her clothes as asked, nothing to put on again; every record with a face holds her face, hair
     and body as the data names them (2.1.9 BARBER HAIR, characters.py: the owner's PS5, 2026-12-19, drew her own hair kit as a
     bald head with a bandana, so her hair is the barber's now: its hairstyle in every record with a face and in the row, its
     colour in the colour row the save has, none of her own hair kits; 2.1.8 wanted her own hair and the colour row out); the outfit worn holds her clothes; the other character and the other sections are as the
     look writer allows (characters._check ran); the save still reads everywhere (money.scan, the outfits, the wardrobe) and
     Save Doctor finds the same as before; the same again changes nothing; "back" with the kept copy gives the save back byte
     for byte, "back" without one gives the own look and no piece of hers in a record with a face.
  B  Build from IDs: Bella's list as it was posted on the Mic Scripts Discord (scratchpad notes, pasted whole) reads into the
     same pieces as her card (the match is her card, 'same'), with the ids no table places named and kept out. Written as a
     look of its own (look 'npc', the same writer): it holds every piece asked, the same again changes nothing, back with the
     copy gives the save back byte for byte, Save Doctor finds nothing new. A look of pieces of two cards (a face of one, the
     hair of another) for Lucia and for Jason the same way.
  C  The writer for a look not in Save Garage's table (characters._write_look) gives exactly what his own apply() gives for
     looks of his table (Bella and five more), on the section of each save.
  D  Refusals, nothing written: no face, her own face, two heads, a weapon, an unknown id, a piece of the other character, a
     state no look writes, too many pieces, broken shapes, an npc list with sliders or with a card's id, clothes for the other
     body, a stale change.
  E  Reading texts: the states after a piece ('· base', '· 0x', '.0x', 'state'), decorations and prints after '->' and 'print',
     each id once, the cap on ids.
Run: python -B engine/test_npc_build.py     (some minutes)"""
import glob
import hashlib
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import characters as C  # noqa: E402
import look_hair as LH  # noqa: E402
import money  # noqa: E402
import new_looks_data as D  # noqa: E402
import npc_ids as N  # noqa: E402
import play_as as PA  # noqa: E402
from sgx164 import charlooks as CL  # noqa: E402

OK, BAD = [], []
T0 = time.time()
ROWS = {'characters': True}                                  # the policy with the Characters rows (the owner's build)
BELLA_TEXT = '''Bella = look 10 of the Jack of Hearts dancers' model, street ped b26357cb (64-bit model key 0x4280DAAFAEE27BD2).
Face: NOT one of the hc_stripper_joh_head heads; the base female head with the head_fr1_lat_009 face shape.
Clothes & accessories
- Fishnet top, pink (basetopstights_fr1_001): 0x7ED2FC44 · base
- Bikini top, pink (brabikini_fr1_002): 0x1B02918E · base   (print 0xB0CB92CA)
- G-string, pink (undiesgstring_fr1_004): 0xD6744D94 · base  (print 0xE9A4A230)
- Slides, pink (shoescourts_fr1_021): 0x57A36742 · base
- Necklace / choker (necklacemulti_fr1_003): 0x932B8C0A · 0xED8CF9C6
- Piercings (piercingsmulti_fr1_019): 0x2E08E739 · 0xC259C4D2
- Nails, pink: 0xFD95910D · base ; Toenails, pink: 0x59CCBEC6 · base
Hair
- Hair (hairlob_fr1_041_straight, long straight): 0x9E2DD625
- Brows 0x59BA7F9E ; Lashes 0x6FC9C623
- Colours of hair / brows / lashes (their reading): 0x45225F28, 0x103632D5, 0x72C83830
Face & body
- Head 0xA392AAD2 ; Eyes 0x9489247F ; Teeth 0x9A20772D ; Eye caps 0xADB206B7
- Hands 0x6675A3A8 ; Feet 0x06BED6F8 (both already in Lucia's wardrobe)
- Body/face shape (14 pieces): 0x3FB179C9 0x62EDB869 0x0A4780C5 0xBC186131 0x55BC168D 0x53F9A174
  0x8418F394 0x4F49AC80 0x01F83D44 0x78DBDD55 0xE2CF81E3 0x3C70EF3C 0xA5AE809C 0xE98904DF
- Skin 0xF9B17643 ; skin detail 0xE77A427D (category 0x86397E66, preset 0x877BEF8B)
- Makeup / skin details: 0xA5C67ADC (full makeup 0x76AB74A5, 7 layers), 0x39EA9A83 (lip colour 0xB80D61EB)
Tattoos (kit -> decoration preset, tag d9f1087b)
- 0x83129B21 -> 0x47F9A760 floral feather (tintable)
- 0x2F1B9CE7 -> 0xBCFB1049 heart, dagger and roses with a banner (tintable)
- 0xCBC16C0C -> 0x7361AAAA full-colour snake'''
LEFT_OUT = {'83129b21', '2f1b9ce7', 'cbc16c0c', 'a5c67adc'}  # 2.1.3 to 2.1.7 left these out (MIC_LEFT_OUT); 2.1.8 places them by role (MIC_ROLES)


def check(ok, name, detail=''):
    (OK if ok else BAD).append(name)
    if not ok:
        print('FAIL', name, str(detail)[:400], flush=True)


def raised(fn, *a, **k):
    try:
        fn(*a, **k)
    except (C.PlayAsError, money.SaveError, N.NpcError) as e:
        return getattr(e, 'code', None) or str(e) or type(e).__name__
    except Exception as e:                                   # noqa: BLE001
        return type(e).__name__
    return 'none'


def saves(most=20):
    """The newest real saves of this PC, each once, whose Lucia and Jason can take a look (characters.read: no problem)."""
    home = Path.home()
    found = glob.glob(str(home / 'GTA6SaveEditor' / 'consoles' / '*' / 'sessions' / '*' / 'dec' / 'sdimg_SAVEDATASARC*' / 'SARC*'))
    found += glob.glob(str(home / 'Documents' / 'GTA VI Saves' / '*' / '*' / 'SARC*'))
    found = [f for f in found if '.secrets' not in f and os.path.basename(f).lower() != 'config.json' and os.path.isfile(f)]
    seen, out = set(), []
    for f in sorted(found, key=os.path.getmtime, reverse=True):
        b = Path(f).read_bytes()
        h = hashlib.sha256(b).digest()
        if h in seen:
            continue
        seen.add(h)
        try:
            r = C.read(b)
        except Exception:                                    # noqa: BLE001 - not a save the editor reads
            continue
        if len(r) == 2 and not any(x['problem'] for x in r) and r[0]['now'] == 'own':
            out.append(f)
        if len(out) >= most:
            break
    return out


def same_file(x, b):
    """x is the save b, byte for byte: as it was, or as the editor writes it back unchanged (the same sections, the editor's zero
    padding at the end, money._rebuild: a few saves were padded otherwise by the game), as test_body_sliders_126.py compares."""
    if x == b:
        return True
    ents, secs, gaps, head, tail = money._load(b)
    return x == money._rebuild(head, [list(e) for e in ents], secs, gaps, tail)


def card_kits(inv, look):
    p = C._preset(inv, look)
    return {g: [tuple(x) for x in p[g]] for g in CL.GROUPS}, [tuple(x) for x in p['outfit']]


def state(b, inv):
    return C._state(C._section(b), inv)


def holds(b, inv, groups, outfit, dressed):
    """Every record with a face holds each piece of the groups (with its state); with the clothes, the outfit worn holds them
    (at the state the look writer gives clothes) and is worn."""
    s = state(b, inv)
    want = {x for g in CL.GROUPS for x in groups[g]}
    bad = [('%08x' % k) for k in s['faces'] if not want <= set(map(tuple, s['kits'][k]))]
    if dressed:
        worn = {x for x, _ in s['kits'].get(PA.MAIN, [])}
        if not {x for x, _ in outfit} <= worn or PA._hash(s['ent'][PA.K_ACTIVE]) != PA.MAIN:
            bad.append('outfit worn')
    return not bad and bool(s['faces']), bad


def doctor(b):
    import save_doctor as SD
    d = SD.scan(b)
    return d['ok'], d['score'], [f.get('id') for f in d['problems']]


def readers(b0, b1, inv, name):
    """The editor's readers read the edited save as they read the one before (the other character as it was), and Save Doctor
    finds the same."""
    import neon_outfits as NO
    for what, fn, more in (('money.scan', money.scan, (ROWS,)), ('outfits', NO.outfits, (inv,)), ('outfit list', NO.outfit_list, (inv,)),
                           ('wardrobe', NO.wardrobe_list, (inv,)), ('characters', C.read, ())):
        check(raised(fn, b1, *more) == 'none', '%s: %s reads it' % (name, what))
    check(NO.outfits(b1, 1 - inv) == NO.outfits(b0, 1 - inv), '%s: the other character’s outfits are as they were' % name)
    check(C.read(b1)[1 - inv] == C.read(b0)[1 - inv], '%s: the other character reads as before' % name)
    check(doctor(b1) == doctor(b0), '%s: Save Doctor finds the same as before' % name, (doctor(b0), doctor(b1)))


def change(inv, look, now='own', **kw):
    return dict({'src': 'characters', 'inv': inv, 'idx': 0, 'value': 0, 'newValue': 1, 'now': now, 'look': look, 'clothes': True}, **kw)


# ---- A, B, C on each save ----

def per_save(path, k):
    b = Path(path).read_bytes()
    name = '%s/%s' % (Path(path).parent.name[-14:], Path(path).name)
    own = C.own(b, 0)
    check(own is not None, '%s: Lucia’s own look can be kept' % name)
    if own is None:
        return
    groups, outfit = card_kits(0, 'bella')
    bh = C._barber_of(0, 'bella')                            # 2.1.9 BARBER HAIR (module text, A): the barber's hair, not her own
    hers = {x for x, _ in groups['hair']} - set(C.CD.OWN['lucia']) - LH.kits(0, 'bella') if bh else set()
    had = C.CR.rows(C._text_of(b, C.INV) or b'', 'lucia')
    # A. Bella, the editor's own way: Prepare's money.patch, the kept copy beside the change (own_looks.with_copies)
    for dressed in ((True, False) if k < 6 else (True,)):
        try:
            out, log = money.patch(b, [change(0, 'bella', clothes=dressed, own=own, here=True)], ROWS)
        except money.SaveError as e:
            check(False, '%s: Bella goes in (clothes %s)' % (name, dressed), e)
            continue
        r = C.read(out)[0]
        check((r['now'], r['clothes'], r['again'], r['fell']) == ('bella', dressed, False, None),
              '%s: reads as Bella, %s her clothes' % (name, 'with' if dressed else 'without'), r)
        ok, bad = holds(out, 0, dict(groups, hair=[]) if bh else groups, outfit, dressed)          # (2.1.9: her hair below)
        check(ok, '%s: every record with a face holds Bella’s pieces%s' % (name, ', the outfit worn her clothes' if dressed else ''), bad)
        if bh:
            s1 = state(out, 0)
            check(all([x for x, _ in s1['kits'][f] if CL.is_style_kit('lucia', x)] == [bh['style']] for f in s1['faces'])
                  and not {x for f in tuple(s1['faces']) + (PA.MAIN,) for x, _ in s1['kits'].get(f, [])} & hers and (C._style(C._text_of(out, C.INV), 'lucia') or {}).get('item') == bh['style'],
                  '%s: her hair is the barber’s %s in every record with a face and in the row, none of her own hair kits (2.1.9)' % (name, bh['style']), sorted(hers))
        check(any(x.get('what') == 'characters' and x.get('look') == 'bella' for x in log), '%s: the log names Bella' % name, log)
        check(C.apply(out, [{'inv': 0, 'look': 'bella', 'clothes': dressed, 'own': own}]) == (out, []), '%s: the same again changes nothing' % name)
        if dressed:
            readers(b, out, 0, name + ' Bella')
            rows = {kk: v['item'] for kk, v in C.CR.rows(C._text_of(out, C.INV), 'lucia').items()}
            want = (bh['colour'] if 'colour' in had else None) if bh else None
            check(rows.get('colour') == want, '%s: the barber’s hair colour row holds the barber’s colour of her hair where the save has that row (2.1.9 BARBER HAIR; '
                  '2.1.8 took it out with her own colour 45225f28)' % name, rows)
        back, blog = C.apply(out, [{'inv': 0, 'look': 'own', 'own': own}])
        check(same_file(back, b) and blog and blog[0].get('back') == 'copy', '%s: back with the kept copy: the save byte for byte' % name)
        if k < 6:
            back2, _ = C.apply(out, [{'inv': 0, 'look': 'own', 'own': None}])
            s2 = state(back2, 0)
            left = {x for f in s2['faces'] for x, _ in s2['kits'][f]} & {x for g in CL.GROUPS for x, _ in groups[g] if x not in C.CD.OWN['lucia']}
            check(C.read(back2)[0]['now'] == 'own' and not left, '%s: back without a copy: the own look, no piece of Bella’s face, hair or body' % name, left)
    # B. Build from IDs: the posted list reads into the card's pieces; written as a look of its own, the same writer
    rd = N.read('lucia', BELLA_TEXT)
    m = rd['match'] or {}
    check(m.get('id') == 'bella' and m.get('same') and m.get('clothes') and not rd['problems'], '%s: the posted list is Bella’s card' % name, m)
    npc = dict(rd['npc'], name='Bella from IDs')
    try:
        out, log = money.patch(b, [change(0, 'npc', npc=npc, own=own, here=True)], ROWS)
    except money.SaveError as e:
        check(False, '%s: the list goes in as a look of its own' % name, e)
        return
    p = N.custom('lucia', npc)
    ok, bad = holds(out, 0, {g: [tuple(x) for x in p[g]] for g in CL.GROUPS}, p['outfit'], True)
    check(ok and log and log[0].get('npc') == p['id'], '%s: the look from ids: every record with a face holds each piece, the outfit worn its clothes' % name, (bad, log))
    check(C.apply(out, [{'inv': 0, 'look': 'npc', 'npc': npc, 'clothes': True, 'own': own}]) == (out, []), '%s: the look from ids again changes nothing' % name)
    if k < 8:
        readers(b, out, 0, name + ' look from ids')
    back, blog = C.apply(out, [{'inv': 0, 'look': 'own', 'own': own}])
    check(same_file(back, b), '%s: back from the look from ids with the kept copy: byte for byte' % name)
    # two cards in one look (a face of one, the hair of another): for Lucia on every save, for Jason on a few
    for inv, face, hair in ((0, 'bella', 'vicki'),) + (((1, 'cal_2', 'raul_2'),) if k < 5 else ()):
        fg, hg = card_kits(inv, face)[0], card_kits(inv, hair)[0]
        mix = {'face': [list(x) for x in fg['face']], 'hair': [list(x) for x in hg['hair']], 'body': [list(x) for x in fg['body']], 'outfit': [], 'name': 'Mix'}
        own_i = C.own(b, inv) if C.read(b)[inv]['now'] == 'own' else None
        try:
            out, log = C.apply(b, [{'inv': inv, 'look': 'npc', 'npc': mix, 'clothes': False, 'own': own_i}])
        except C.PlayAsError as e:
            check(False, '%s: %s with %s’s hair goes in' % (name, face, hair), e)
            continue
        q = N.custom(C.WHO[inv], mix)
        ok, bad = holds(out, inv, {g: [tuple(x) for x in q[g]] for g in CL.GROUPS}, [], False)
        check(ok and C.apply(out, [{'inv': inv, 'look': 'npc', 'npc': mix, 'clothes': False, 'own': own_i}]) == (out, []),
              '%s: %s with %s’s hair holds both, and again changes nothing' % (name, face, hair), bad)
        if own_i:
            check(same_file(C.apply(out, [{'inv': inv, 'look': 'own', 'own': own_i}])[0], b), '%s: and back byte for byte' % name)
    # the head Bella shares with a look of Save Garage's our page leaves out (tools/gen_new_looks.py SHARED): his look written by his
    # own writer still reads as another look here, never as Bella
    if k < 3:
        his = CL.apply(b, {'experimental': True, 'lucia': {'preset': 'ped_73a079d7'}})[0]
        check(C.read(his)[0]['now'] == 'mixed' and C._state(C._section(his), 0)['faces'], '%s: his look with Bella’s head reads as another look, not Bella' % name, C.read(his)[0]['now'])
    # C. the writer for a look not in his table gives what his apply() gives for the looks of his table
    if k < 6:
        t = C._section(b)
        for inv, look in ((0, 'bella'), (0, 'vicki'), (0, 'andrea'), (1, 'cal'), (1, 'alien'), (1, 'kai')):
            p2 = C._preset(inv, look)
            try:
                mine = C._write_look(t, inv, p2)
                his = C._charlooks(b, t, inv, p2['id'], list(CL.GROUPS))
            except C.PlayAsError as e:
                mine, his = 'refused %s' % e, 'x'
            check(mine == his, '%s: the writer for a look of ids = his apply() (%s)' % (name, look))


# ---- D ----

def refusals(b):
    own = C.own(b, 0)
    rd = N.read('lucia', BELLA_TEXT)
    good = dict(rd['npc'], name='x')
    head = next(x for x in good['face'] if x[0] == 'a392aad2')
    vicki = card_kits(0, 'vicki')[0]
    jason_head = next(k for k, _ in card_kits(1, 'cal')[0]['face'] if C._role('jason', k) == 'head')
    weapon = next('%08x' % h for h, e in __import__('sgx.items', fromlist=['ITEMS']).ITEMS.items() if e.get('k') == 'weapon')
    own_head = next(k for k, r in sorted(C.CD.OWN['lucia'].items()) if r == 'head' and k not in N.CHILD)   # (her start head is in CHILD too)
    mr1 = next(k for k, v in __import__('neon_outfits').known_ids().items() if k != -1 and v and v[1] == 'mr1')
    cases = {
        'no face': dict(good, face=[x for x in good['face'] if x != head]),
        'her own face': dict(good, face=[x for x in good['face'] if x != head] + [[own_head, CL.BASE]]),
        'two heads': dict(good, face=good['face'] + [[k, CL.BASE] for k, _ in vicki['face'] if C._role('lucia', k) == 'head']),
        'a weapon': dict(good, outfit=good['outfit'] + [[weapon, CL.BASE]]),
        'an unknown id': dict(good, face=good['face'] + [['83129b21', CL.BASE]]),
        'a piece of Jason': dict(good, face=[x for x in good['face'] if x != head] + [[jason_head, CL.BASE]]),
        'a state no look writes': dict(good, body=[[good['body'][0][0], '1e2f0834']] + good['body'][1:]),
        'a piece in the wrong group': dict(good, hair=good['hair'] + [good['body'][0]], body=good['body'][1:]),
        'a piece twice': dict(good, body=good['body'] + [good['body'][-1]]),
        'too many pieces': dict(good, body=good['body'] * 5),
        'clothes for Jason’s body': dict(good, outfit=good['outfit'] + [['%08x' % mr1, CL.BASE]]),
        'not a list': dict(good, face='a392aad2'),
        'a broken id': dict(good, face=good['face'] + [['A392AAD2', CL.BASE]]),
        'something more': dict(good, more=1),
        'no list': None,
        'a head only looks the page leaves out have': dict(good, face=[x for x in good['face'] if x != head] + [[sorted(N._known('lucia')['left'])[0], CL.BASE]]),
    }
    for why, npc in cases.items():
        got = raised(C.apply, b, [{'inv': 0, 'look': 'npc', 'npc': npc, 'clothes': True, 'own': own}])
        check(got == 'unknown', 'refused, nothing written: %s' % why, got)
    check(raised(C.apply, b, [{'inv': 0, 'look': 'npc', 'npc': good, 'shape': {}, 'own': own}]) == 'unknown', 'refused: a look from ids with sliders')
    check(raised(C.apply, b, [{'inv': 0, 'look': 'bella', 'npc': good, 'own': own}]) == 'unknown', 'refused: a card with a list of ids')
    check(raised(C.apply, b, [{'inv': 1, 'look': 'npc', 'npc': good, 'own': None}]) == 'unknown', 'refused: Lucia’s pieces on Jason')
    niko = card_kits(1, 'hitman')[0]
    check(raised(C.apply, b, [{'inv': 1, 'look': 'npc', 'npc': {'face': [list(x) for x in niko['face']], 'hair': [], 'body': [], 'outfit': []}, 'own': None}]) == 'unknown',
          'refused: Niko Bellic’s head in a look from ids (his recipe goes in whole, as its card)')
    check(raised(money.patch, b, [change(0, 'npc', now='bella', npc=good, own=own)], ROWS) == 'stale_item', 'refused: a change made on another look (stale)')
    check(raised(N.custom, 'lucia', dict(good, face=good['face'] + [['83129b21', CL.BASE]])) == 'refused', 'npc_ids refuses by name')
    check(raised(N.read, 'mandy', 'x') == 'bad_request' and raised(N.parse, None) == 'bad_request', 'npc_ids: a character or a text that is none')


# ---- E ----

def texts():
    got = N.parse('a: 0x0000AAAA · base, b 0x0000BBBB · 0xED8CF9C6 c 0x0000CCCC.0x1E2F0834 d 0x0000DDDD state 0x12345678 '
                  'e 0x0000EEEE -> 0x0000FFFF; print 0x00001111 again 0x0000aaaa, 0x00002222 | 0x00003333 0X00004444 deadbeef1 x00005555')
    check(got == [('0000aaaa', CL.BASE, None), ('0000bbbb', 'ed8cf9c6', None), ('0000cccc', '1e2f0834', None), ('0000dddd', '12345678', None),
                  ('0000eeee', None, None), ('0000ffff', None, 'deco'), ('00001111', None, 'deco'), ('00002222', None, None), ('00003333', None, None),
                  ('00004444', None, None)], 'parse: states, decorations and prints, each id once, nothing from longer words', got)
    many = ' '.join('0x%08x' % (0x10000000 + n) for n in range(N.MAX_IDS + 40))
    check(len(N.parse(many)) == N.MAX_IDS, 'parse: at most MAX_IDS ids from one text')
    rd = N.read('lucia', BELLA_TEXT)
    by = {x['id']: x for x in rd['pieces']}
    check(all(by[k]['ok'] for k in LEFT_OUT), 'Bella’s tattoos and make-up are known now (2.1.8, gen_new_looks MIC_ROLES: the role Save Garage gives their category)', {k: (by[k].get('ok'), by[k].get('why'), by[k].get('cat')) for k in LEFT_OUT})
    check(all(by[k]['why'] == 'deco' for k in ('47f9a760', 'bcfb1049', '7361aaaa', 'b0cb92ca', 'e9a4a230')), 'decorations and prints are no pieces')
    check(rd['counts']['clothes'] == 8 and all(by[k]['ok'] and by[k]['cat'] == 'clothes' for k in ('7ed2fc44', '1b02918e', 'd6744d94', '57a36742', '932b8c0a', '2e08e739', 'fd95910d', '59ccbec6')),
          'her 8 clothes are clothes for Lucia', rd['counts'])
    check(by['932b8c0a']['state'] == 'ed8cf9c6' and by['2e08e739']['state'] == 'c259c4d2', 'the choker and the piercings keep their states')
    check(by['a392aad2']['cat'] == 'face' and by['9e2dd625']['cat'] == 'hair' and by['3fb179c9']['cat'] == 'body' and by['f9b17643']['cat'] == 'skin'
          and by['39ea9a83']['cat'] == 'tattoos', 'each piece in its part of the page')
    card = C._preset(0, 'bella')
    got = {g: {k for k, _ in rd['npc'][g]} for g in CL.GROUPS}
    want = {g: {k for k, _ in card[g]} for g in CL.GROUPS}
    check(got == want and {k for k, _ in rd['npc']['outfit']} == {k for k, _ in card['outfit']}, 'the posted list gives exactly the pieces of the card, her colours too (2.1.8: no barber colour in the card)', (got, want))
    sys.path.insert(0, str(HERE.parent / 'tools'))
    try:
        import gen_new_looks as G
    finally:
        sys.path.remove(str(HERE.parent / 'tools'))
    check(G.NOT.pattern == C._NOT.pattern and not G.MIC_LEFT_OUT and set(G.MIC_ROLES) == LEFT_OUT and C._SHARED[0].get('a392aad2', [(0, '')])[0][1] == 'bella'
          and (0, 'ped_73a079d7') not in C._OURS, 'the generator leaves out what characters.py leaves out; Bella’s head is shared with a look the page leaves out')
    check(D.NEW[-1][1] == 'bella' and 'six.mics.dev' in D.MIC_SOURCE and LEFT_OUT <= {k for g in CL.GROUPS for k, _ in card[g]},
          'the data: Bella last, Mic Scripts named, her tattoos and make-up in her look (2.1.8)')
    j = N.read('jason', BELLA_TEXT)
    jb = {x['id']: x for x in j['pieces']}
    check('no_head' in j['problems'] and all(jb[k]['why'] == 'other' for k in ('a392aad2', '9489247f', '9e2dd625', '7ed2fc44', '1b02918e')),
          'for Jason the list is Lucia’s: her face, hair and clothes are refused as hers, and no look goes in', (j['problems'], {k: jb[k].get('why') for k in ('a392aad2', '9e2dd625', '7ed2fc44')}))


def main():
    texts()
    paths = saves(int(sys.argv[sys.argv.index('--most') + 1]) if '--most' in sys.argv else 20)
    print('saves: %d (%.0f s)' % (len(paths), time.time() - T0), flush=True)
    check(len(paths) >= (15 if '--most' not in sys.argv else 1), 'about 20 real saves of this PC were found', len(paths))
    for k, p in enumerate(paths):
        t = time.time()
        sha = hashlib.sha256(Path(p).read_bytes()).hexdigest()
        per_save(p, k)
        check(hashlib.sha256(Path(p).read_bytes()).hexdigest() == sha, 'the save on disk is as it was')
        print('  %2d %s  %.1f s' % (k + 1, Path(p).name, time.time() - t), flush=True)
    if paths:
        refusals(Path(paths[0]).read_bytes())
    print('%d passed, %d failed (%.0f s)' % (len(OK), len(BAD), time.time() - T0))
    sys.exit(1 if BAD else 0)


if __name__ == '__main__':
    main()
