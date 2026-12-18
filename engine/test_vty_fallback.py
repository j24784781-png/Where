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
    tmp = tempfile.TemporaryDirectory(); app.KEYSRC_FILE = Path(tmp.name) / 'keysource.json'
    def fresh():
        app.KEYSRC['bad'] = {}; app.KEYSRC['last'] = None
        try: app.KEYSRC_FILE.unlink()
        except OSError: pass
    app.velocity_on = lambda: True
    app.G.key = 'stand-in key'
    app.G.derive = g_ok

    fresh(); calls.clear(); app.V.derive = v_ok
    check(ks.derive(CH, SH, timeout=30) == KEY_V and calls == ['V'], 'A: Velocity on and working: its key, GarlicSaves not asked', calls)

    fresh(); calls.clear(); app.V.derive = v_fail; n0 = len(app.JOB['log'])
    got = ks.derive(CH, SH, timeout=30)
    said = logs()[n0:]
    check(got == KEY_G and calls[0] == 'V' and calls[1][0] == 'G' and 0 < calls[1][1] <= 30, 'A: Velocity fails: GarlicSaves makes the key, in the time left', calls)
    check(any('GarlicSaves makes it instead' in m and 'could not be reached' in m for m in said), 'A: the log says why and who makes it instead', said)
    check('velocity' in app._ks_bad() and app.KEYSRC_FILE.exists(), 'A: the failure is remembered (also on disk)')

    calls.clear(); app.V.derive = v_ok
    check(ks.derive(CH, SH, timeout=30) == KEY_G and calls == [('G', calls[0][1])], 'A: remembered: GarlicSaves is asked first now, Velocity not again', calls)
    app.KEYSRC['bad'] = None
    check('velocity' in app._ks_bad(), 'A: a restart reads the memory back from disk')
    app.KEYSRC['bad'] = {'velocity': [time.time() - 1, 'old']}
    calls.clear()
    check(ks.derive(CH, SH, timeout=30) == KEY_V and calls == ['V'], 'A: after the pause Velocity is first again', calls)

    fresh(); calls.clear(); app.V.derive = v_fail
    check(ks.derive(CH, SH, timeout=None) == KEY_G and calls[1][0] == 'G', 'A: no time limit given: GarlicSaves after Velocity', calls)

    def v_cap(c, s, timeout=None, abort=None): calls.append(('V', timeout)); raise velocity.VelocityError('Velocity did not finish the job in time (stand-in)')
    fresh(); calls.clear(); app.V.derive = v_cap
    ks.derive(CH, SH, timeout=100)
    check(calls[0][1] <= 60 and calls[1][1] >= 39, 'A: the first try never takes all the time (60% at most), the second gets the rest', calls)
    fresh(); calls.clear(); ks.derive(CH, SH, timeout=None)
    check(calls[0][1] == app.KEYSRC_FIRST, 'A: no limit: the first try still stops at KEYSRC_FIRST', calls)

    # GarlicSaves first (Velocity off) and failing: Velocity (no account) makes it
    def g_busy(c, s, timeout=None, abort=None): calls.append(('G', timeout)); raise garlic.GarlicRateLimited('rate limited (stand-in)')
    fresh(); calls.clear(); app.velocity_on = lambda: False; app.G.derive = g_busy; app.V.derive = v_ok; n0 = len(app.JOB['log'])
    got = ks.derive(CH, SH, timeout=30)
    check(got == KEY_V and calls[0][0] == 'G' and calls[1] == 'V', 'A: Velocity off, GarlicSaves busy: Velocity makes the key by itself', calls)
    check(any('GarlicSaves is busy' in m and 'Velocity (free, no account) makes it instead' in m for m in logs()[n0:]), 'A: the log says GarlicSaves was busy and Velocity took over')

    fresh(); calls.clear(); app.G.derive = g_ok
    check(ks.derive(CH, SH, timeout=30) == KEY_G and calls == [('G', 18.0)] or (calls and calls[0][0] == 'G' and len(calls) == 1), 'A: Velocity off and GarlicSaves working: Velocity never asked', calls)

    # no GarlicSaves key: Velocity only
    fresh(); calls.clear(); app.G.key = ''; app.velocity_on = lambda: True; app.V.derive = v_ok
    check(ks.derive(CH, SH, timeout=30) == KEY_V and calls == ['V'] and ks.order() == [app.V], 'A: no GarlicSaves key: Velocity only', calls)
    check(ks.need_key() is None, 'A: no GarlicSaves key but Velocity on: the relay goes on (Velocity needs no key)')
    app.velocity_on = lambda: False
    try:
        ks.need_key(); refused = False
    except garlic.GarlicNoKey:
        refused = True
    check(ks.order() == [] and refused, 'A: no GarlicSaves key and Velocity off: nothing is asked, the relay closes at once (as before)')
    app.velocity_on = lambda: True

    # both fail: one plain line, in the log and as the task's error (not "EOFError 0/40 bytes")
    def g_refused(c, s, timeout=None, abort=None): calls.append(('G', timeout)); raise garlic.GarlicError('API job creation is disabled for this worker key')
    fresh(); calls.clear(); app.G.key = 'stand-in key'; app.V.derive = v_fail; app.G.derive = g_refused
    app.JOB['id'] = (app.JOB.get('id') or 0) + 1
    try:
        ks.derive(CH, SH, timeout=30); msg = None
    except garlic.GarlicError as e:
        msg = str(e)
    check(msg and 'Velocity could not be reached' in msg and 'GarlicSaves refused your key' in msg and 'Log in to GarlicSaves again' in msg,
          'A: both fail: one plain line naming both and what to do', msg)
    app.KEY_BAD['job'] = None
    e = app._job_error('pair_failed', 'Pairing stopped (EOFError): connection closed after 0/40 bytes', app.Fail('pair_failed', 'x'))
    check(e['detail'] == msg, 'A: the pairing error shows those plain words, not "EOFError 0/40 bytes"', e)

    fresh(); calls.clear(); app.G.derive = g_ok; app.V.derive = v_fail
    try:
        ks.derive(CH, SH, timeout=30, abort=lambda: True); ok = False
    except Exception:
        ok = len(calls) <= 1
    check(ok, 'A: the transfer side hung up: no second try', calls)

    def v_slow(c, s, timeout=None, abort=None):
        calls.append('V'); time.sleep(0.2); raise velocity.VelocityError('Velocity did not finish the job in time (stand-in)')
    fresh(); calls.clear(); app.V.derive = v_slow
    try:
        ks.derive(CH, SH, timeout=2.5); ok = False
    except garlic.GarlicError:
        ok = calls == ['V']
    check(ok, 'A: under 3 s left: no second try (the PS5 would not wait)', calls)
    fresh()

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
