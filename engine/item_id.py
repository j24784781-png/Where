"""2026-12-18 Trial: "Add clothing by item ID" in Create your outfit (ui/outfit-studio.js). The owner: "Yes, do that", on a
user's "The item id bro like we used to" and the box Save Garage (by NotHGM) has for it ("Clothing item ID: use hex with or
without 0x. Item IDs are not model or texture hashes"). Users find a piece on GTA VI Explorer (six.mics.dev, by Mic
Scripts: its clothes pages list "Item ids (save files)") and paste its id; Mic's whole list is not copied into the page.

READ ONLY: nothing here writes a save. A piece it finds goes into the outfit the page is making the way a card of Create
goes in (the same state and wardrobe place), and the Outfit editor's own check (app.outfit_editor_check) and write
(app._oe_write: Save Garage's Outfit editor, its read-back included) decide what is saved, as for every other piece.

parse(text) -> the id (int): 8 hexadecimal digits, with or without 0x, in any case, spaces around them trimmed. Anything
  else raises Refused: id_empty (nothing typed), id_format (7 or 9 digits, a letter that is no hex digit, a name ...),
  id_zero (0x00000000).

lookup(b, nth, text) -> what the id is for character nth (0 Lucia, 1 Jason) of save bytes b, never None:
  {'id', 'ok', 'why', 'kind', 'name', 'tone', 'pic', 'slot', 'place', 'cat', 'sub', 'state', 'allow', 'seen', 'made', 'guess',
   'trial'} (guess: the engine knows no wardrobe place for the piece; 'slot' is the one its kind has: six.mics.dev's
   suggestion, else the one 9 in 10 of Create's cards of that kind share, as Create guesses a card's)
  kind 'card'   one of the colours Create shows as a card (outfit_builder.studio: the list the page has): the card's state,
                wardrobe place, why and allow. The page puts it on as a tap on that card does: ok True whatever why says
                (the card goes on the same way; the Outfit editor's check then says what keeps it from being saved).
       'piece'  a piece of clothing in one colour (known()) made for this character's body that is no card. Its state, why
                and allow are the ones Create gives a piece of an outfit that no card has (outfit_builder.build's
                'pieces': the same code). ok only when nothing refuses it:
                  allow False  the Outfit editor takes it for this character as it is (seen True: the game wrote it
                               for this character, in this save or in its own outfits)
                  allow True   it goes in only the way Save Garage's Outfit editor takes such a piece, with the outfit's
                               "Allow" (allowUnwritten, Trial), and only when its wardrobe place is known (the engine's, else
                               its kind's: guess): else no_slot, so the page keeps one piece a place (two at one place hid
                               outfits on a PS5; Save Garage's check only compares places it knows). seen True: a costume
                               piece of the game's own outfits for this character (unowned_garment: Create's "Costume");
                               seen False: nothing shows the game writing it for this character (unverified_garment:
                               six.mics.dev's list knows it, or Save Garage's lists of other characters' pieces do), and the
                               page says so first ("We have never seen this ID in a save. Keep your backup.")
  Refused (ok False, why): id_empty, id_format, id_zero (parse); not_clothing ('kind' says what it is: weapon, vehicle,
  hair, makeup, tattoo, phone, item; the editor's own lists: Save Garage's item list, weapons.json, vehicles.json, the
  Barber's hair and the tattoos; and nails, make-up, hair and beards by their kind's name, which Create has no card of,
  unless the game's item list calls the piece clothing);
  unknown_id (no list here knows it as a piece in one colour, known(), and it is no piece of Create's for this save: of
  its outfits, of what is worn, of its ready looks; never guessed. Save Garage's own Add by item code never writes such
  a code (sgx/itemcode.py); the template and base ids six.mics.dev lists beside a garment's colours are such ids and
  must never be written (Mic, 2026-12-03); and its wardrobe place can't be known); other_body ('made': whose body the
  piece is made for); no_slot (above); and the reason Create gives a piece (story_garment, hideout_watch, hides_outfit,
  garment_dropped, not_shown, unknown_state, unowned_garment ...: outfit_builder's own).
Astra XO by JazzBuzz, GPL-3.0."""
import json
import os
import re

import neon_outfits as N
import outfit_builder as B
import outfit_studio as ST
import lookcodes
from sgx import garmentdata
from sgx import garmentdrops
from sgx import garmentfamilies as GF
from sgx import garmentnames
from sgx import items
from sgx import outfitdata as D
from sgx import tryonpieces
try:
    import npcindex
except ImportError:
    npcindex = None

WHO = ('lucia', 'jason')
RIG = ('fr1', 'mr1')
BASE = '44e21c90'
ID = re.compile(r'(?:0[xX])?([0-9a-fA-F]{8})')
# the kinds of Save Garage's item list that are no clothing, in the page's words for them
KINDS = {'weapon': 'weapon', 'weapon_kit': 'weapon', 'attachment': 'weapon', 'camo': 'weapon', 'finish': 'weapon',
         'hair': 'hair', 'makeup': 'makeup', 'nail_polish': 'makeup', 'toenail_polish': 'makeup', 'grillz': 'makeup',
         'tattoo': 'tattoo', 'phone_wallpaper': 'phone', 'phone_case': 'phone', 'phone_ringtone': 'phone', 'phone_tint': 'phone'}


class Refused(ValueError):
    """A text that is no item id: str(e) is id_empty, id_format or id_zero."""


def parse(text):
    """The item id a typed text names (module docstring), as an int."""
    if not isinstance(text, str) or not text.strip():
        raise Refused('id_empty')
    m = ID.fullmatch(text.strip())
    if not m:
        raise Refused('id_format')
    g = int(m.group(1), 16)
    if not g:
        raise Refused('id_zero')
    return g


def _here():
    return os.path.dirname(os.path.abspath(__file__))


def _ints(x, out):
    """Every int of 0x10000 or more in a JSON value (hashes, not counts), into the set out."""
    if isinstance(x, bool):
        return
    if isinstance(x, int):
        if 0x10000 <= x <= 0xffffffff:
            out.add(x)
    elif isinstance(x, dict):
        for k, v in x.items():
            if k != '_meta':
                _ints(v, out)
    elif isinstance(x, list):
        for v in x:
            _ints(v, out)


def _json(*parts):
    try:
        with open(os.path.join(_here(), *parts), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


_NOT = {}


def not_clothing(g):
    """What an id is when one of the editor's own lists says it is no clothing: 'weapon', 'vehicle', 'hair', 'makeup',
    'tattoo', 'phone' or 'item' (any other kind of Save Garage's item list outside the wardrobe), else None. Piercings are
    jewellery: Create has cards of them, in either list. Built once."""
    if not _NOT:
        out = {}
        for k, e in items.ITEMS.items():
            if KINDS.get(e.get('k')):
                out[k] = KINDS[e['k']]
            elif e.get('l') != 4 and e.get('k') not in ('clothing', 'piercing'):
                out[k] = 'item'
        w = _json('neon', 'weapons.json')
        found = set()
        _ints(w.get('weapons') if isinstance(w, dict) else None, found)
        _ints(w.get('ammo') if isinstance(w, dict) else None, found)
        _ints(w.get('part_slots') if isinstance(w, dict) else None, found)
        for x in found:
            out.setdefault(x, 'weapon')
        v = _json('neon', 'vehicles.json')
        found = set()
        _ints(v.get('models') if isinstance(v, dict) else None, found)
        for x in found:
            out.setdefault(x, 'vehicle')
        try:
            from sgx import hairdata
            for x in set(hairdata.STYLES) | set(hairdata.COLOURS):
                out.setdefault(x, 'hair')
        except (ImportError, AttributeError, TypeError):
            pass
        try:
            from sgx import barber
            for who in barber.BY_ID.values():
                for by in who.values():
                    for h in by:
                        out.setdefault(int(h, 16), 'hair')
        except (ImportError, AttributeError, TypeError, ValueError):
            pass
        try:
            from sgx import tattoodata
            for h in tattoodata.TATTOOS:
                out.setdefault(int(h, 16), 'tattoo')
        except (ImportError, AttributeError, TypeError, ValueError):
            pass
        out[-1] = None                                   # built (even when a list is missing)
        _NOT.update(out)
    return _NOT.get(g)


_SLOTS = {}


def kind_slot(code, nth):
    """The wardrobe place six.mics.dev's list (engine/neon/clothes_ids.json) suggests for a garment kind ('hoodiezip') of
    character nth's body, as an int, or None. A suggestion: its own notes say so (type and body, from garments.json)."""
    if not _SLOTS:                                       # built whole, then kept (another request may ask meanwhile)
        d, out = _json('neon', 'clothes_ids.json'), {None: None}
        try:
            for c, rig, _name, slot in d['types']:
                if slot:
                    out.setdefault((c, rig), int(slot, 16))
        except (TypeError, KeyError, ValueError):
            pass
        _SLOTS.update(out)
    return _SLOTS.get((code, RIG[nth]))


def _type_of(g):
    """(type word, body) of a garment by its model's name, where a list here has one: ('giletbiker', 'mr1'), else (None, None).
    The lists: six.mics.dev's ids, the NPC pieces' index, the game's name of it, the garment family Save Garage files it in."""
    h = '%08x' % g
    k = N.known_ids().get(g)
    if k:
        return k[0], k[1]
    x = npcindex.info(g) if npcindex is not None else None
    m = re.match(r'([a-z0-9]+)_([a-z]{1,2}\d)_', (x or {}).get('model') or '')
    if m:
        return m.group(1), m.group(2)
    n = (items.ITEMS.get(g) or {}).get('n') or (garmentdata.FOUND.get(h) or (None,))[0] or ''
    m = re.match(r'garment_(?:s\d+_)?([a-z0-9]+)_([a-z]{1,2}\d)_', n) or re.match(r'[LJ]:([a-z0-9]+)_([a-z]{1,2}\d)_', (GF.VARIANTS.get(h) or [''])[0] or '')
    return (m.group(1), m.group(2)) if m else (None, None)


def made_for(g):
    """'lucia' or 'jason': whose body a piece is made for, else None. lookcodes.body_of first (the game's own name of it, the
    game outfits that hold it, the try-on lists, the NPC pieces' index, six.mics.dev's rig: what app._oe_guard refuses a
    place's Allow by), then the garment family Save Garage files it in ('L:' Lucia's, 'J:' Jason's): 987 pieces of those
    families have no name body_of reads (Lucia's Balcony bra 49400ca6 is one); before it our own catalogue, when it lists the
    piece for one of them only (Lucia's Bandana headband fe12bff8). The four pieces both characters wear (lookcodes.SHARED)
    are nobody's."""
    if g in lookcodes.SHARED:
        return None
    w = lookcodes.body_of(g)
    if w:
        return w
    by = _ours_by().get(g)                               # our own catalogue lists it for one of them only
    if by and len(by) == 1:
        return WHO[next(iter(by))]
    key = (GF.VARIANTS.get('%08x' % g) or [''])[0] or ''
    return 'lucia' if key.startswith('L:') else 'jason' if key.startswith('J:') else None


def known(g, mics=True):
    """Whether a list here knows id g as a piece of clothing in one colour (of either character's body or of another one):
    Save Garage's item list (wardrobe items), its try-on pieces, pieces only in the game's outfits, its names and garment
    families, the game's own outfits, our catalogue, the garments a PS5 drops (garmentdrops: Create refuses them by name,
    garment_dropped) and (mics) six.mics.dev's colour-level ids. NOT the index of other
    characters' pieces alone (npcindex): it holds the game's template and base ids of their outfits too (e3edf7ce and
    d7c598c2 beside the military belt 54c397b0, whose model six.mics.dev lists with that one colour id only), which must
    never be written to a save (Mic, 2026-12-03); 2,667 of its ids are such ids of a model six.mics.dev lists colours of."""
    h = '%08x' % g
    e = items.ITEMS.get(g)
    return bool((e and e.get('l') == 4) or h in items.TRY_ON or h in tryonpieces.BY_ID or h in items.ONLY_IN
                or (h in garmentnames.LABELS and garmentnames.LABELS[h][4] != 'kind') or h in garmentdata.FOUND
                or h in GF.VARIANTS or h in _game_kits() or (mics and g in N.known_ids()) or g in _ours() or g in garmentdrops.DROPPED)


def mics_only(g):
    """2026-12-18 (the lead: such pieces count for "an outfit made only of those"): whether six.mics.dev's colour-level list
    is the only list here that knows piece g (int): known() without it says no. No player's own clothing: mostly other
    characters' colours on the player bodies. app._oe_npc_only counts it with the pieces only other characters wear (an
    outfit made only of those came out empty on a PS5), unless the save shows the game writing it for that character."""
    return (g & 0xffffffff) in N.known_ids() and not known(g & 0xffffffff, mics=False)


_GUESS = {}


def place_guess(nth, code, cat, sub):
    """The wardrobe place nearly all of character nth's cards of a kind share (outfit_builder.static's own rule for a card
    whose place no list gives: 9 in 10 of them), by the type word ('giletbiker'), else by category and sub category: an
    int, or None. Built once a character."""
    if nth not in _GUESS:
        from sgx import equip
        count = {}
        for t in B.static(nth)['tiles']:
            for h in t['ids']:
                s = equip._kit_slot(int(h, 16), {})
                if s is None:
                    continue
                for key in (('type', B.type_word(h)), (t['cat'], t['sub'])):
                    n = count.setdefault(key, {})
                    n[s] = n.get(s, 0) + 1
        _GUESS[nth] = {k: max(n, key=n.get) for k, n in count.items()
                       if k[1] and k[1] != 'more' and max(n.values()) >= 0.9 * sum(n.values())}
    G = _GUESS[nth]
    return G.get(('type', code)) if code and ('type', code) in G else G.get((cat, sub))


_KITS, _OURS = set(), set()


def _game_kits():
    """The pieces (hex) of the game's own outfits (Save Garage's outfitdata), built whole once."""
    if not _KITS:
        _KITS.update({g for o in D.OUTFITS for g, _ in o['kits']} | {'-'})
    return _KITS


def _ours():
    """The pieces (int) of our own catalogue of both characters (neon_outfits.garment_catalog), built whole once."""
    if not _OURS:
        _OURS.update(set(_ours_by()) | {-1})
    return _OURS


_BY = {}


def _ours_by():
    """{piece (int): {0, 1}: the characters our own catalogue lists it for}, built whole once."""
    if not _BY:
        out = {}
        for n in (0, 1):
            for x in N.garment_catalog(n):
                out.setdefault(x['item'] & 0xffffffff, set()).add(n)
        _BY.update(out)
    return _BY


def _answer(h, **x):
    out = {'id': h, 'ok': False, 'why': None, 'kind': None, 'name': None, 'tone': None, 'pic': None, 'slot': None,
           'place': None, 'cat': None, 'sub': None, 'state': None, 'allow': False, 'seen': False, 'made': None, 'guess': False,
           'trial': True}
    out.update(x)
    return out


def _card(d, h):
    """(tile, colour) of Create's card that has colour h in this save's data d, else (None, None)."""
    for t in d.get('tiles') or ():
        for v in t['v']:
            if v['id'] == h:
                return t, v
    return None, None


def _piece(b, nth, h):
    """Piece h as Create shows a piece of an outfit that no card has (outfit_builder.build's 'pieces'): the same code
    gives its name, state, why and allow, as if one of the save's looks held it."""
    from sgx import outfiteditor as OE
    r = OE.read(b)
    d = ST.studio(b, nth, r)
    d = dict(d, looks=list(d.get('looks') or ()) + [{'id': 'item-id', 'name': '', 'kind': 'item-id', 'kits': [[h, BASE]]}])
    return B.build(b, nth, d, r)['pieces'].get(h)


def lookup(b, nth, text):
    """What item id `text` is for character nth of save b (module docstring). Reads only."""
    try:
        g = parse(text)
    except Refused as e:
        return _answer(None, why=str(e))
    h, who = '%08x' % g, WHO[nth]
    d = B.studio(b, nth)
    t, v = _card(d, h)
    if t is not None:                                    # a card of Create: as a tap on it
        return _answer(h, ok=True, kind='card', name=t['name'], tone=v.get('tone'), pic=v.get('pic') or t.get('pic'),
                       slot=t.get('slot'), place=t.get('place'), cat=t.get('cat'), sub=t.get('sub'), state=v['state'],
                       why=v.get('why'), allow=bool(v.get('allow')), seen=v.get('why') != 'unverified_garment', made=who)
    kind = not_clothing(g)
    if kind:                                             # a weapon, a car, hair ...: the editor's own lists say so
        return _answer(h, why='not_clothing', kind=kind, name=_name(g))
    here = _in_save(d, h)
    if not known(g) and not here and h not in (d.get('pieces') or {}):     # nothing here knows it: never guessed. Create's
        return _answer(h, why='unknown_id')              # own pieces (of the save's outfits and of its ready looks) count
    other = WHO[1 - nth]
    if made_for(g) == other:                             # the other body's (its name, its game outfits, its family): never here
        return _answer(h, why='other_body', made=other, name=_name(g), pic=N._item_pic(g))
    code, rig = _type_of(g)
    clothing = (items.ITEMS.get(g) or {}).get('k') in ('clothing', 'piercing')     # the game's item list says so: its kind word
    if code and B._NO_TILE_TYPE.match(code) and not clothing:    # nails, make-up, hair, a beard: Create has no card of these
        return _answer(h, why='not_clothing', kind='hair' if code.startswith(('hair', 'beard', 'eyebrow')) else 'makeup', name=_name(g))
    p = (d.get('pieces') or {}).get(h) or _piece(b, nth, h)
    if not p:
        return _answer(h, why='unknown_id')
    shy = {'%08x' % x for x in N.not_shown()} | set((getattr(tryonpieces, 'NOT_SHOWN', None) or {}).get(who) or ())
    name = p.get('name') if not B._NO_TILE_NAME.search(p.get('name') or '') else None
    cat, sub = p.get('cat'), p.get('sub')
    if (cat, sub) == ('other', 'more') and code:         # a piece no list names: its kind's category
        cat, sub = B.categorize(h, code)
    guess = None
    if not p.get('slot') and rig in (None, RIG[nth]):    # the engine knows no place: six.mics.dev's for its kind, else Create's
        guess = kind_slot(code, nth) if code else None
        guess = guess if guess is not None else place_guess(nth, code, cat, sub)
    slot = p.get('slot') or (ST._hex(guess) if guess is not None else None)
    x = dict(name=name or _name(g), tone=p.get('tone'), pic=p.get('pic') or N._item_pic(g), slot=slot,
             place=ST._place(int(slot, 16)) if slot else 'extras', cat=cat, sub=sub, state=p.get('state') or BASE, made=who,
             guess=guess is not None)
    why = 'not_shown' if h in shy else p.get('why')
    if why == 'not_compatible':                          # made for the other body (the game never put it on this one)
        return _answer(h, why='other_body', **dict(x, made=made_for(g) or other))
    if why and not p.get('allow'):
        return _answer(h, kind='piece', why=why, **x)
    if p.get('allow'):                                   # only with Allow (Save Garage's way): its place must be known
        if not slot:
            return _answer(h, kind='piece', why='no_slot', **x)
        return _answer(h, ok=True, kind='piece', why=why, allow=True, seen=why != 'unverified_garment', **x)
    return _answer(h, ok=True, kind='piece', seen=True, **x)


def _in_save(d, h):
    """Whether this character's outfits or what it wears hold piece h (the save's own proof, Save Garage's rule)."""
    return any(k == h for o in d.get('outfits') or () for k, _ in o.get('kits') or ()) \
        or any(k == h for k, _ in (d.get('now') or {}).get('kits') or ())


def _name(g):
    """A name for a piece no card has: the game's or Save Garage's, else the index of other characters' pieces, else
    six.mics.dev's name of its kind, else None."""
    h = '%08x' % g
    n = garmentnames.label(g) or (items.ITEMS.get(g) or {}).get('t')
    if n:
        return ST._label(n) or n
    x = npcindex.info(g) if npcindex is not None else None
    if x and x.get('kind'):
        return x['kind']
    k = N.known_ids().get(g)
    if k and k[2]:
        return k[2]
    if h in garmentdata.FOUND:
        return ST._clean(garmentdata.FOUND[h][0])
    return None
