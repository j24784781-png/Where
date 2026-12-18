"""Build from IDs (Trial, editor 2.1.3; the owner: "I want my users to be ... very smooth to find other, to build their own like [NPC]",
"when they add like the hashes", "the same editors we are using ... not a new editor"). A list of piece ids as players share them
(Mic Scripts' lists on their Discord, a whole message pasted as it is) read into the look of another character for Lucia or Jason:
each piece sorted into Face, Hair, Body, Skin, Tattoos or Clothes, with what is known of it. NOTHING HERE WRITES A SAVE: such a
look is written by characters.apply (look 'npc'), the Characters writer with all its checks, exactly as the looks of its cards.
Astra XO's own code; the tables it reads are Save Garage's (engine/sgx161, engine/sgx, by NotHGM, GPL-3.0), VIce Studio's
(new_looks_data.py, by Loomirr, GPL-3.0) and six.mics.dev's clothes ids (engine/neon/clothes_ids.json, Mic Scripts, with permission).

READING (read(who, text))
  Every id of 8 hex digits in the text (0x or not; at most MAX_IDS), in its order, each once. A state written right after an id
  belongs to it ('· base', '· 0xED8CF9C6', '0x932B8C0A.0xED8CF9C6', 'state 0x...'); an id right after '->' or 'print' is what
  Mic's lists name as the decoration or the print of the piece before it, and no piece. Each id gets:
    'cat'    the part of the page: face (head, eyes, eye caps, teeth, brows, lashes and Jason's beards), hair (the hairstyle
             and its colours), body (hands, feet, build and the body's shape), skin (skin, skin details, make-up, body marks),
             tattoos, clothes; '' for an id that is none of these
    'role'   what our tables say it is (Save Garage's roles: head, eyes, shape ...; 'garment' for clothes)
    'name'   a name where a table has one
    'seen'   'own' (the character's own piece), 'looks' (the looks of our Characters page that wear it: 'by', best known
             first, at most SHOW, and 'more'), 'game' (a look of Save Garage's that our page leaves out, or the barber),
             'clothes' (a garment six.mics.dev or the game's item list knows), '' (never seen here)
    'ok'     it can go into the look: a piece our tables give a role and that a look of this character, the character's own data
             or the barber has (a hair colour with a role is enough: it is no part of a body); else 'why': 'unknown' (no table of
             ours knows it for this character: the writer could not place it, or it could be made for the other body, and "back to
             the own look" could not take it out again), 'other' (a piece of the other character), 'item' (a
             weapon, a car part, a phone item: no piece of a look), 'shop' (a tattoo or make-up the parlours and the salon
             sell: those go on with the Tattoo editor), 'state' (a state no look writes), 'child' (the head of a child),
             'private' (also a piece only looks the Characters page leaves out have), 'whole' (the head of a look written whole,
             Niko Bellic's recipe: only as its card), 'deco' (a decoration or a print of the piece before it), 'many' (past MAX_PIECES)
  'match': the look of our Characters page whose head is in the list and of which the list holds the most (its share, and
  'same' when the list is that look: every piece of its face, hair and body but its colour kits, and its clothes).
  'npc': the pieces that can go in, by group as the writer takes them ({'face', 'hair', 'body', 'outfit'}), and 'problems':
  why the whole look cannot go in yet ('no_head': no face; 'own_head': the character's own face, no other character's;
  'two_heads', 'two_eyes', 'two_hair', 'half_body': one hand or one foot only).

THE LOOK FOR THE WRITER (custom(who, npc))
  The page sends {'face', 'hair', 'body', 'outfit': [[id, state]], 'name'}; this checks it all again (nothing of the page is
  taken on trust) and gives the look as Save Garage's writer takes a look of his table ('src' 'gen': the player's own skin
  marks stay as for every generated look). Refused (NpcError, nothing written) unless: every piece of a group is one whose role
  puts it in that very group for this character and that a look of the game or the character's own data has (so the writer can
  place it and the way back can take it out); the state is base (a hairstyle may be in the state in which it is not drawn, as
  some looks have it); exactly one head, not the character's own and no child's; at most one eyes and one hairstyle (no eyes:
  the character's own, as the looks of VIce Studio get them); hands and feet together; no piece twice; at most MAX_PIECES in
  the groups and MAX_CLOTHES clothes, each a garment for this character's body. A hair colour or beard colour of the barber
  in it also goes into the barber's row (characters.py, WHAT ELSE IN THE SAVE), so the game shows it.
"""
import hashlib
import re

import characters as CH
import new_looks
from sgx import charlooksdata as CD, hairdata, items
from sgx161 import barber as BB, charlooks as CL

try:                                                         # the clothes ids of six.mics.dev (Mic Scripts), as typed codes find them
    import neon_outfits
except ImportError:                                          # pragma: no cover - always in a build
    neon_outfits = None
try:
    import npcindex
except ImportError:                                          # pragma: no cover
    npcindex = None

WHO = CH.WHO
MAX_TEXT = 20000                                             # characters of a pasted text read
MAX_IDS = 160                                                # ids read from one text
MAX_PIECES = 64                                              # face, hair and body pieces of one look
MAX_CLOTHES = 24
NAME_MAX = 40
SHOW = 3                                                     # looks named per piece
BASE = CL.BASE
HIDDEN_STATE = '612d31ea'                                    # a hairstyle in the state in which it is not drawn (new_looks.HIDDEN)
CHILD = frozenset({'2aeb9589', '802d1754', '383870c5', 'c645e647', 'd3167a24', '144e6ee3'})      # tools/gen_new_looks.py CHILD
PRIVATE = frozenset({'8c8f5410', '2a7a13a4'})                # the drawing groups of hair of the private parts (gen_new_looks PRIVATE)
CATS = ('face', 'hair', 'body', 'skin', 'tattoos', 'clothes')
CAT = {'head': 'face', 'eyes': 'face', 'eyecaps': 'face', 'teeth': 'face', 'brows': 'face', 'lashes': 'face',
       'hair': 'hair', 'haircolour': 'hair', 'hands': 'body', 'feet': 'body', 'build': 'body', 'shape': 'body',
       'complexion': 'skin', 'overlay': 'skin', 'decal': 'skin', 'skinset': 'skin', 'bodydecal': 'skin', 'tattoo': 'tattoos'}
NOT_PIECE = frozenset({'weapon', 'weapon_kit', 'attachment', 'camo', 'finish', 'phone_wallpaper', 'phone_case', 'phone_ringtone',
                       'phone_tint'})
SHOP = frozenset({'tattoo', 'makeup'})                       # sold by the parlours and the salon: written by the Tattoo editor
FIT = {'fr1': 'lucia', 'mr1': 'jason'}
_ID = re.compile(r'(?<![0-9A-Za-z])(?:0[xX])?([0-9a-fA-F]{8})(?![0-9A-Za-z])')
# the state of the id before it: after a middle dot ('· base', '• 0x...'), a full stop with nothing between ('0x...A.0x...'), or the
# word state; never after a comma, a bar or a space alone (those part one piece from the next in players' lists)
_STATE_AFTER = re.compile(r'(?:\s*[·•]\s*|\.|\s*,?\s*\bstate\s*:?\s*)(?:(base)\b|(?:0[xX])?([0-9a-fA-F]{8})(?![0-9A-Za-z]))', re.I)
_DECO_BEFORE = re.compile(r'(?:->|→|=>|\bprint\s*:?)\s*$', re.I)


class NpcError(Exception):
    def __init__(self, code, detail=None):
        super().__init__(code)
        self.code, self.detail = code, detail


# ---------------------------------------------------------------- reading a text
def parse(text):
    """[(id, state or None, 'deco' or None)] of a pasted text, in order, each id once (its first place)."""
    if not isinstance(text, str):
        raise NpcError('bad_request')
    t, out, seen, at = text[:MAX_TEXT], [], set(), 0
    while len(out) < MAX_IDS:
        m = _ID.search(t, at)
        if not m:
            break
        kit, at = m.group(1).lower(), m.end()
        st = _STATE_AFTER.match(t, at)
        state = None
        if st:
            state, at = (BASE if st.group(1) else st.group(2).lower()), st.end()
        deco = 'deco' if _DECO_BEFORE.search(t[max(0, m.start() - 12):m.start()]) else None
        if kit not in seen:                                  # (a state is never read as a piece of its own)
            seen.add(kit)
            out.append((kit, state, deco))
    return out


# ---------------------------------------------------------------- what our tables know
_KNOWN = {}


def _known(who):
    """{'by': {kit: [our looks' names, best known first]}, 'other': {kit} of Save Garage's other looks of this character (not on our
    cards), 'left': {kit} that only the looks our page leaves out have (characters._NOT), 'states': {kit: {states looks write}},
    'outfit': {kit} the clothes of looks, 'wear': {kit: [our looks' names]} of their clothes, 'whole': {the heads of looks written
    whole}}, for one character; read once."""
    if who not in _KNOWN:
        inv = WHO.index(who)
        by, states, outfit, wear = {}, {}, set(), {}
        for n, cid, sg, name, _seen in sorted(CH._TABLE, key=lambda x: CH.SEEN.index(x[4])):
            if n != inv:
                continue
            p = CL.PRESETS[(who, sg)]
            for g in CL.GROUPS:
                for k, s in p[g]:
                    if name not in by.setdefault(k, []):
                        by[k].append(name)
            for k, _ in p.get('outfit') or ():
                if name not in wear.setdefault(k, []):
                    wear[k].append(name)
        other, left = set(), set()
        for (w, sg), p in CL.PRESETS.items():
            if w == who and sg != 'own':
                out = (inv, sg) not in CH._OURS and bool(CH._NOT.search(p.get('name') or ''))     # a look the page leaves out
                for g in CL.GROUPS:
                    for k, s in p[g]:
                        states.setdefault(k, set()).add(s)
                        if k not in by:
                            (left if out else other).add(k)
                if not out:
                    outfit.update(k for k, _ in p.get('outfit') or ())
        heads = {k for n, cid, sg, *_ in CH._TABLE if n == inv and CL.PRESETS[(who, sg)].get('whole')
                 for k, _ in CL.PRESETS[(who, sg)]['face'] if _role(who, k) == 'head'}
        _KNOWN[who] = {'by': by, 'other': frozenset(other), 'left': frozenset(left - other - set(CD.OWN[who])), 'states': states,
                       'outfit': frozenset(outfit | set(wear)), 'wear': wear, 'whole': frozenset(heads)}
    return _KNOWN[who]


def _role(who, kit):
    return CD.OWN[who].get(kit) or CL.ROLES.get(kit)


def _private(kit):
    rec = CL.ALL_CACHE.get(kit)
    m = re.search(rb'"\$0xb53667be":\{"\$data":"0x([0-9a-f]{8})"\}', rec) if rec else None
    return bool(m and m.group(1).decode() in PRIVATE)


def _garment(who, kit):
    """(the body it is made for: 'lucia', 'jason' or 'other', its name) of a garment a table knows, else None."""
    h = int(kit, 16)
    e = items.ITEMS.get(h)
    if e and e.get('k') not in NOT_PIECE and e.get('k') not in SHOP and e.get('k') != 'hair':
        code = e.get('c', '')
        body = who if items.WHO_CODE[who] in code else 'other' if code else None
        return body, e.get('t') or e.get('n') or ''
    k = neon_outfits.known_ids().get(h) if neon_outfits is not None else None
    if k:
        return FIT.get(k[1], 'other'), k[2]
    n = npcindex.info(kit) if npcindex is not None else None
    if n:
        return n.get('body') or 'other', n.get('kind') or ''
    return None


def _name(who, kit, role):
    n = hairdata.NAMES.get(int(kit, 16))
    if n:
        return n
    if role in ('hair', 'haircolour', 'brows', 'lashes') or CL._bkind(who, kit):
        try:
            return BB.name(kit) or ''
        except Exception:                                    # noqa: BLE001 - a name is only shown
            return ''
    return ''


def piece(who, kit, state=None, deco=None):
    """What is known of one id for this character (module text, READING)."""
    other = WHO[1 - WHO.index(who)]
    k = _known(who)
    out = {'id': kit, 'state': state or BASE, 'cat': '', 'role': '', 'name': '', 'seen': '', 'ok': False}
    if deco:
        return dict(out, why='deco')
    e = items.ITEMS.get(int(kit, 16))
    if e and e.get('k') in NOT_PIECE:
        return dict(out, role=e['k'], name=e.get('t') or '', why='item')
    role = _role(who, kit)
    group = CL.group_of(who, kit)
    if e and e.get('k') in SHOP and not role:
        return dict(out, cat='tattoos' if e['k'] == 'tattoo' else 'skin', role=e['k'], seen='game', why='shop')
    if role or (group and (kit in k['by'] or kit in k['other'] or _barber(who, kit))):
        cat = CAT.get(role or '') or {'face': 'face', 'hair': 'hair', 'body': 'body'}.get(group, '')
        x = dict(out, cat=cat, role=role or group, name=_name(who, kit, role))
        by = k['by'].get(kit, [])
        x['seen'] = 'own' if kit in CD.OWN[who] else 'looks' if by else 'game' if (kit in k['other'] or _barber(who, kit)) else ''
        if by:
            x['by'], x['more'] = by[:SHOW], max(0, len(by) - SHOW)
        if kit in CHILD:
            return dict(x, why='child')
        if _private(kit) or kit in k['left']:                # (only looks the Characters page leaves out have it: not offered)
            return dict(x, why='private')
        if kit in k['whole']:                                # the head of a recipe written whole (Niko Bellic): only as its card
            return dict(x, why='whole')
        if kit not in CD.OWN[who] and kit not in k['by'] and kit not in k['other'] and not _barber(who, kit):
            mine = _known(other)
            if kit in CD.OWN[other] or kit in mine['by'] or kit in mine['other']:
                return dict(x, why='other')
            if role != 'haircolour':                         # a hair colour is no part of a body: it goes on any hair; anything
                return dict(x, why='unknown')                # else no look of this character has could be made for the other body
        if group is None or role and CL.GROUP.get(role) != group:
            return dict(x, why='unknown')                    # (the writer would put it where its role does not say)
        st = state or BASE
        if st != BASE and not (st == HIDDEN_STATE and CL.is_style_kit(who, kit)) and st not in k['states'].get(kit, ()):
            return dict(x, why='state')
        return dict(x, ok=True, state=st)
    g = _garment(who, kit)
    if g:
        body, name = g
        x = dict(out, cat='clothes', role='garment', name=name, seen='clothes', state=state or BASE)
        if k['wear'].get(kit):
            x['seen'], x['by'], x['more'] = 'looks', k['wear'][kit][:SHOW], max(0, len(k['wear'][kit]) - SHOW)
        if body != who:
            return dict(x, why='other')
        return dict(x, ok=True)
    mine = _known(other)
    if kit in CD.OWN[other] or kit in mine['by'] or kit in mine['other']:
        return dict(out, cat=CAT.get(_role(other, kit) or '', ''), role=_role(other, kit) or '', why='other')
    return dict(out, why='unknown')


def _barber(who, kit):
    return any(o.get('id') == kit for lst in BB.OFFER.get(who, {}).values() for o in lst)


# ---------------------------------------------------------------- the look and the match
def _groups(who, pieces):
    """{'face', 'hair', 'body', 'outfit'}: the pieces that can go in, in the writer's groups, in their order."""
    out = {'face': [], 'hair': [], 'body': [], 'outfit': []}
    for x in pieces:
        if not x['ok']:
            continue
        if x['cat'] == 'clothes':
            out['outfit'].append([x['id'], x['state']])
        else:
            out[CL.group_of(who, x['id'])].append([x['id'], x['state']])
    return out


def _problems(who, look):
    roles = [_role(who, k) if not CL.is_style_kit(who, k) else 'hair' for g in CL.GROUPS for k, _ in look[g]]
    heads = [k for k, _ in look['face'] if _role(who, k) == 'head']
    out = []
    if not heads:
        out.append('no_head')
    elif len(heads) > 1:
        out.append('two_heads')
    elif CD.OWN[who].get(heads[0]) == 'head':
        out.append('own_head')
    if roles.count('eyes') > 1:
        out.append('two_eyes')
    if roles.count('hair') > 1:
        out.append('two_hair')
    if roles.count('hands') > 1 or roles.count('feet') > 1 or ('hands' in roles) != ('feet' in roles):
        out.append('half_body')
    if sum(len(look[g]) for g in CL.GROUPS) > MAX_PIECES or len(look['outfit']) > MAX_CLOTHES:
        out.append('many')
    return out


def _plain(p, who):
    """A look's kits of the three groups that are not colours, and not the character's own."""
    return {k for g in CL.GROUPS for k, _ in p[g] if k not in CD.OWN[who] and _role(who, k) != 'haircolour' and not CL._bkind(who, k) in ('colour', 'beardColour', 'shade')}


def match(who, look):
    """The look of our Characters page whose head is among the pieces and of which they hold the most, or None (module text)."""
    inv = WHO.index(who)
    have = {k for g in CL.GROUPS for k, _ in look[g]}
    best = None
    for k in have:
        cid = CH._HEADS[inv].get(k)
        if not cid:
            continue
        p = CH._preset(inv, cid)
        mine, got = _plain(p, who), _plain(look, who)
        share = len(mine & got) / len(mine) if mine else 0.0
        if best is None or share > best['share']:
            name = CH._NAMES[(inv, cid)]
            out = {k2 for k2, _ in look['outfit']}
            theirs = {k2 for k2, _ in p.get('outfit') or ()}
            best = {'id': cid, 'name': name, 'share': round(share, 3), 'missing': sorted(mine - got), 'extra': sorted(got - mine),
                    'clothes': bool(theirs) and theirs <= out, 'same': mine == got and out <= theirs}
    return best


def read(who, text):
    """The pasted text read for character who (module text, READING): {'who', 'pieces', 'counts' {cat: n}, 'npc', 'problems',
    'match', 'left' (how many ids were past MAX_IDS: 0)}."""
    if who not in WHO:
        raise NpcError('bad_request')
    got = parse(text)
    pieces, n = [], 0
    for kit, state, deco in got:
        x = piece(who, kit, state, deco)
        if x['ok'] and x['cat'] != 'clothes':
            n += 1
            if n > MAX_PIECES:
                x = dict(x, ok=False, why='many')
        pieces.append(x)
    look = _groups(who, pieces)
    counts = {c: sum(1 for x in pieces if x['cat'] == c) for c in CATS}
    return {'who': who, 'pieces': pieces, 'counts': counts, 'npc': look, 'problems': _problems(who, look), 'match': match(who, look)}


def _clean_name(name):
    s = re.sub(r'[\x00-\x1f\x7f-\x9f​-‏ -‮⁦-⁩﻿<>]', ' ', name if isinstance(name, str) else '')
    return re.sub(r'\s+', ' ', s).strip()[:NAME_MAX]


def custom(who, npc):
    """The look characters.apply writes for a list the page sends (module text, THE LOOK FOR THE WRITER), or NpcError."""
    if who not in WHO or not isinstance(npc, dict) or set(npc) - {'face', 'hair', 'body', 'outfit', 'name'}:
        raise NpcError('bad_request')
    look, every = {}, []
    for g in ('face', 'hair', 'body', 'outfit'):
        lst = npc.get(g, [])
        if not isinstance(lst, list) or len(lst) > (MAX_CLOTHES if g == 'outfit' else MAX_PIECES):
            raise NpcError('bad_request')
        look[g] = []
        for x in lst:
            if not isinstance(x, list) or len(x) != 2 or not all(isinstance(y, str) and re.fullmatch(r'[0-9a-f]{8}', y) for y in x):
                raise NpcError('bad_request')
            p = piece(who, x[0], x[1])
            if not p['ok']:
                raise NpcError('refused', '%s: %s' % (x[0], p.get('why')))
            if (g == 'outfit') != (p['cat'] == 'clothes') or g != 'outfit' and CL.group_of(who, x[0]) != g:
                raise NpcError('refused', '%s: not %s' % (x[0], g))
            look[g].append((x[0], p['state']))
            every.append(x[0])
    if len(every) != len(set(every)):
        raise NpcError('refused', 'twice')
    if not any(_role(who, k) == 'eyes' for k, _ in look['face']):
        eyes = next(k for g in CL.GROUPS for k in CL.OWN_LOOK[who][g] if CD.OWN[who].get(k) == 'eyes')
        look['face'].append((eyes, BASE))                    # (as the looks of VIce Studio without eyes get them)
    bad = _problems(who, look)
    if bad:
        raise NpcError('refused', bad[0])
    if sum(len(look[g]) for g in CL.GROUPS) > MAX_PIECES:
        raise NpcError('refused', 'many')
    key = hashlib.sha256(repr((who, [look[g] for g in ('face', 'hair', 'body', 'outfit')])).encode()).hexdigest()[:12]
    p = {'id': 'npc_' + key, 'who': who, 'name': _clean_name(npc.get('name')) or 'NPC', 'model': '', 'fit': 'fr1' if who == 'lucia' else 'mr1',
         'about': '', 'src': 'gen', 'gen': True, 'kind': 'npc', 'outfits': 1,
         **{g: [list(x) for x in look[g]] for g in CL.GROUPS}, 'outfit': [list(x) for x in look['outfit']]}
    p['worn'], p['faceOnly'] = CL.worn_of(p), CL.face_only(p)
    if tuple(new_looks.HIDDEN[who]) in {tuple(x) for x in look['hair']}:      # no hair: the hairstyle that is not drawn (characters._tidy)
        p['hidden'] = True
    rows = {}
    for kind, grp in (('colour', 'hair'), ('beardColour', 'face')):
        ids = {o['id'] for o in BB.OFFER.get(who, {}).get(kind, []) if o.get('source') == 'barber'}
        got = [k for k, _ in look[grp] if k in ids]
        if len(got) == 1:
            rows[kind] = got[0]
    if rows:
        p['rows'] = rows
    return p


def same_as_card(who, npc):
    """The id of the look of our Characters page that this list IS (match 'same'), or None: such a list goes in as that card."""
    look = {g: [tuple(x) for x in npc.get(g, [])] for g in ('face', 'hair', 'body', 'outfit')}
    m = match(who, look)
    return m['id'] if m and m['same'] else None


NEW_HIDDEN = new_looks.HIDDEN                               # (for the tests: the hidden hairstyle of each character)
