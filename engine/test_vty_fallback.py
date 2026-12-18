"""2.1.4: Velocity -> GarlicSaves by itself, and GarlicSaves' "this key may not make jobs" said as such.

A. app._KeySource.derive with Velocity on: Velocity's key when it makes one; when Velocity fails, GarlicSaves makes the key
   (with this PC's GarlicSaves key, in the time left) and the log says so; no GarlicSaves key, a hung-up transfer side or no
   time left: Velocity's error as before; Velocity off: GarlicSaves only, Velocity never asked.
B. app.key_refused and app._job_error: "API job creation is disabled for this worker key" (a user's log, 2026-12-18) and
   "invalid api key" end as key_rejected (Log in to GarlicSaves again), not as "No story save found".
C. app.unlock_slots: every save refused that way ends the download as key_rejected at once, with one job sent.
Stand-ins only: no network, no PS5, no real key. Run: python -I -B -X utf8 engine/test_vty_fallback.py"""
import os, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app, garlic, velocity

PASS, FAIL = [], []
def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    print('PASS' if ok else 'FAIL', name, '' if ok else detail)

KEY_V, KEY_G = b'v' * 40, b'g' * 40
CH, SH = '00' * 16, '11' * 16
real = dict(velocity_on=app.velocity_on, vderive=app.V.derive, gderive=app.G.derive, gkey=app.G.key, unlock_files=app.unlock_files)
calls = []
def v_ok(c, s, timeout=None, abort=None): calls.append('V'); return KEY_V
def v_fail(c, s, timeout=None, abort=None): calls.append('V'); raise velocity.VelocityError('Velocity could not be reached (stand-in)')
def g_ok(c, s, timeout=None, abort=None): calls.append(('G', timeout)); return KEY_G
def logs(): return [x['m'] for x in app.JOB['log']]
try:
    ks = app._KeySource()
    app.velocity_on = lambda: True
    app.G.key = 'stand-in key'
    app.G.derive = g_ok

    calls.clear(); app.V.derive = v_ok
    check(ks.derive(CH, SH, timeout=30) == KEY_V and calls == ['V'], 'A: Velocity on and working: its key, GarlicSaves not asked', calls)

    calls.clear(); app.V.derive = v_fail; n0 = len(app.JOB['log'])
    got = ks.derive(CH, SH, timeout=30)
    said = logs()[n0:]
    check(got == KEY_G and calls[0] == 'V' and calls[1][0] == 'G' and 0 < calls[1][1] <= 30, 'A: Velocity fails: GarlicSaves makes the key, in the time left', calls)
    check(any('GarlicSaves makes it instead' in m for m in said), 'A: the log says GarlicSaves made it instead', said)

    calls.clear()
    check(ks.derive(CH, SH, timeout=None) == KEY_G and calls[1] == ('G', None), 'A: no time limit given: GarlicSaves with none either', calls)

    calls.clear(); app.G.key = ''
    try:
        ks.derive(CH, SH, timeout=30); ok = False
    except velocity.VelocityError:
        ok = calls == ['V']
    check(ok, 'A: no GarlicSaves key on this PC: Velocity\'s error, as before', calls)

    calls.clear(); app.G.key = 'stand-in key'
    try:
        ks.derive(CH, SH, timeout=30, abort=lambda: True); ok = False
    except velocity.VelocityError:
        ok = calls == ['V']
    check(ok, 'A: the transfer side hung up: no second try', calls)

    def v_slow(c, s, timeout=None, abort=None):
        calls.append('V'); time.sleep(0.2); raise velocity.VelocityError('Velocity did not finish the job in time (stand-in)')
    calls.clear(); app.V.derive = v_slow
    try:
        ks.derive(CH, SH, timeout=2.5); ok = False
    except velocity.VelocityError:
        ok = calls == ['V']
    check(ok, 'A: under 3 s left after Velocity: no GarlicSaves try (the PS5 would not wait)', calls)

    calls.clear(); app.velocity_on = lambda: False; app.V.derive = v_ok
    check(ks.derive(CH, SH, timeout=30) == KEY_G and calls == [('G', 30)], 'A: Velocity off: GarlicSaves only, Velocity never asked', calls)

    # B
    msg = 'API job creation is disabled for this worker key'
    check(app.key_refused(msg) and app.key_refused('Invalid API key') and not app.key_refused('GarlicSaves is busy') and not app.key_refused(None),
          'B: key_refused knows both refusals and nothing else')
    e = app._job_error('download_failed', msg, garlic.GarlicError(msg))
    check(e['code'] == 'key_rejected' and e['detail'] == app.KEY_MSG, 'B: the refusal ends as key_rejected with the log-in-again words', e)

    # C: a download whose every save GarlicSaves refuses that way
    sent = []
    def refuse(files, out, on_line, on_log):
        sent.append(len(files)); raise garlic.GarlicError(msg)
    app.unlock_files = refuse
    with tempfile.TemporaryDirectory() as d:
        sess = Path(d); orig = sess / 'orig'; orig.mkdir()
        todo = []
        for name in ('sdimg_SAVEDATASARC0000', 'sdimg_SAVEDATASARC0001', 'sdimg_sce_sdmemory'):
            (orig / name).write_bytes(os.urandom(4096)); todo.append(orig / name)
        real_cache = app.from_cache
        app.from_cache = lambda *a, **k: False
        try:
            app.JOB['id'] = (app.JOB.get('id') or 0) + 1
            try:
                app.unlock_slots(sess, todo); code = None
            except app.Fail as f:
                code = app._job_error(f.code, getattr(f, 'detail', '') or '', f)['code']
        finally:
            app.from_cache = real_cache
    check(code == 'key_rejected' and len(sent) == 1, 'C: every save refused: key_rejected at once, one job sent (not "No story save found")', (code, sent))
    # D: Velocity's certificate check: a refused first certificate list (a user's "certificate has expired") goes on with
    # the other list, which is kept; a refusal by both is Velocity's error, as before (no network: stand-in openers)
    import ssl, urllib.error
    vv = velocity.Velocity()
    good = lambda req, timeout=None: type('R', (), {'status': 200, 'read': lambda s: b'{}', '__enter__': lambda s: s, '__exit__': lambda s, *a: None})()
    def expired(req, timeout=None): raise urllib.error.URLError(ssl.SSLCertVerificationError(1, 'certificate verify failed: certificate has expired'))
    vv._opens = [expired, good]; vv._open = expired
    st, _ = vv._call('GET', '/x', timeout=5)
    check(st == 200 and vv._open is good, 'D: the first certificate list refused: the other one is used and kept', st)
    vv._opens = [expired, expired]; vv._open = expired
    try:
        vv._call('GET', '/x', timeout=5); ok = False
    except velocity.VelocityError as e:
        ok = 'certificate' in str(e)
    check(ok, 'D: both lists refused: Velocity\'s error, as before')
    check(len(velocity.Velocity()._opens) == 2, 'D: two certificate lists (the program\'s own, certifi, and Windows\' own)')
finally:
    app.velocity_on = real['velocity_on']; app.V.derive = real['vderive']; app.G.derive = real['gderive']; app.G.key = real['gkey']
    app.unlock_files = real['unlock_files']
print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
