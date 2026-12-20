# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
r"""2.1.17: a reconnect reads the last download outside LOCK (engine/app.py: use_console -> restore_async -> restore_session).

A user's page said "The app is not running. Please reopen GTA6 Save Editor." after 2.1.16. At start (auto_connect) and on
Connect, use_console read every save of the last download (restore_session -> read_slot) while it held LOCK, and /api/state
answers under LOCK: the page asked 3 times, 5 s each, then gave up although the editor was only reading.

  python -I engine/test_restore_unlocked.py

  0  control: a read done while LOCK is held (as 2.1.16 did) makes GET /api/state wait for it: this test sees that
  A  Connect (POST /api/console) with a slow read (the real read_slot of 10 real saves, each after a short wait): Connect
     answers at once, GET /api/state answers within 1 s all through the read and says restoring; then the download is on the
     page (its 10 saves, the PS5 user) and restoring is off
  B  at start (auto_connect, which holds LOCK around use_console): the same
  C  Connect to another PS5 while the read runs: the other PS5 wins; the read stops and is not put on the page (log line)
  D  a download started while the read runs (POST /api/download): the download wins; the read is not put on the page
  E  Connect pressed twice: the newer read goes on the page, the older one is dropped: never two
  F  My saves (2.1.11 review): a copy of this PS5 open with no PS5 stays open on Connect, and no read starts
  G  as before: nothing to open (older than RESTORE_HOURS, uploaded, made with the Free key): no read, restoring never on; a
     download whose decrypt did not finish starts the account task again; restore_session() called directly still opens it

No network, no PS5 (probe_host stood in, loopback names only), no GarlicSaves key; a temp data folder and Documents folder;
real saves: copies of engine\testdata\vehicles (untracked test data).
"""
import json, os, shutil, sqlite3, struct, sys, tempfile, threading, time, types, urllib.error, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(errors='replace')
import app  # noqa: E402

PASSED, FAILED = [], []
SAVES = HERE / 'testdata' / 'vehicles'
U1, TITLE, ACC = '1e3b5404', 'PPSA01547', 'a1b2c3d4e5f60718'      # a PS5 user, GTA VI, an account id (made up)
SLOTS = ['sdimg_SAVEDATASARC%04d' % i for i in range(1, 10)] + ['sdimg_sce_sdmemory']
FAST = 1.0                                     # s: /api/state must answer within this while a read runs


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' :: %s' % (str(detail)[:600],)), flush=True)
    return bool(ok)


def sfo(subtitle, account, saved):
    """A small param.sfo as sfo_fields reads it (as engine/test_mysaves.py makes it)."""
    rows = [('PARAMS', 0x0004, struct.pack('<104xQ8x', saved), 0x80), ('SAVEDATA_LIST_PARAM', 0x0004, b'\x07\x00\x00\x2a', 4),
            ('SUBTITLE', 0x0204, subtitle.encode('utf-8') + b'\0', 128), ('TITLE_ID', 0x0204, TITLE.encode() + b'\0', 16)]
    keys, offs = b'', []
    for k, *_ in rows:
        offs.append(len(keys))
        keys += k.encode() + b'\0'
    kt, dt = 20 + 16 * len(rows), 0x200
    p = bytearray(0x400)
    struct.pack_into('<4sIIII', p, 0, b'\0PSF', 0x101, kt, dt, len(rows))
    at = 0
    for i, (k, fmt, data, mx) in enumerate(rows):
        struct.pack_into('<HHIII', p, 20 + 16 * i, offs[i], fmt, len(data), mx, at)
        p[dt + at:dt + at + len(data)] = data
        at += mx
    p[kt:kt + len(keys)] = keys
    p[0x15c:0x164] = bytes.fromhex(account)
    return bytes(p)


def inner(slot):
    return 'memory.dat' if slot == 'sdimg_sce_sdmemory' else slot.replace('sdimg_SAVEDATA', '')


def download(host, saves, age=0.0, decrypted=True, extra=None):
    """One PS5 download of `host` as job_download and load_account leave it, `age` seconds old: its library (the images, a
    stand-in lock), its metadata.db (the GTA VI entry and the user), orig\\, the unlocked saves (dec\\), account.json."""
    name = time.strftime('%Y%m%d-%H%M%S', time.localtime(time.time() - age))
    sess = app.DATA / 'consoles' / host / 'sessions' / name
    lib = sess / 'lib'
    images = lib / 'Saves' / U1 / TITLE
    images.mkdir(parents=True)
    db = lib / 'Transfer-Metadata' / 'metadata.db'
    db.parent.mkdir(parents=True)
    con = sqlite3.connect(str(db))
    con.execute('CREATE TABLE dir_entry_info_tbl (id INTEGER, path TEXT)')
    con.execute('CREATE TABLE user_info_tbl (user_id INTEGER, user_name TEXT, login_id TEXT, online_id TEXT)')
    con.execute('INSERT INTO dir_entry_info_tbl VALUES (57, ?)', ('/user/home/%s/savedata/%s' % (U1, TITLE),))
    con.execute('INSERT INTO user_info_tbl VALUES (?, ?, ?, ?)', (int(U1, 16), 'VicePlayer', '', ''))
    con.commit()
    con.close()
    (sess / 'orig').mkdir()
    for slot, data in saves.items():
        d = sess / 'dec' / slot
        (d / 'sce_sys').mkdir(parents=True)
        (d / 'sce_sys' / 'param.sfo').write_bytes(sfo('Save ' + slot[-4:], ACC, 1797580000))
        (d / inner(slot)).write_bytes(data)
        (images / slot).write_bytes(b'ENC0' + data)
        shutil.copyfile(images / slot, sess / 'orig' / slot)
    acc = {'entryId': 57, 'owner': U1, 'title': TITLE, 'name': 'VicePlayer', 'saved': 0, 'downloaded': True, 'new': False}
    (sess / 'account.json').write_text(json.dumps(acc), 'utf-8')
    (sess / 'accounts.json').write_text(json.dumps([acc]), 'utf-8')
    if decrypted:
        (sess / 'decrypted').write_text(U1, 'utf-8')
    for rel, text in (extra or {}).items():
        (sess / rel).write_text(text, 'utf-8')
    return sess


def console(n):
    """A PS5 as console_answer gives it (12 hex digits, 8 hex digits). Its host is a loopback name: never contacted."""
    return {'host': '127.0.0.%d' % (10 + n), 'name': 'PS5 test %d' % n, 'hostId': 'aabbccddee%02x' % n, 'firmware': '00000000'}


GATE = {'hold': None, 'entered': threading.Event(), 'delay': 0.0, 'calls': []}
GATE_LOCK = threading.Lock()
REAL_READ = app.read_slot


def slow_read_slot(name, top, standalone=False):
    """read_slot as on a slow PC: the first call may wait on a gate (GATE['hold']), every call waits GATE['delay'], then the
    real read_slot reads the real save."""
    with GATE_LOCK:
        hold, GATE['hold'] = GATE['hold'], None
        GATE['calls'].append(str(top))
    if hold is not None:
        GATE['entered'].set()
        hold.wait(30)
    if GATE['delay']:
        time.sleep(GATE['delay'])
    return REAL_READ(name, top, standalone)


def restores():
    return [t for t in threading.enumerate() if t.name == 'gse-restore']


def wait_restores(timeout=90):
    end = time.monotonic() + timeout
    for t in restores():
        t.join(max(0.1, end - time.monotonic()))
    return not restores()


def wait_job(timeout=30):
    end = time.monotonic() + timeout
    while app.JOB['status'] == 'running' and time.monotonic() < end:
        time.sleep(0.05)
    return app.JOB['status']


def logged(text):
    return [x['m'] for x in app.JOB['log'] if text in x['m']]


def fresh(**kw):
    """The page's state as after a start of the editor: no PS5, no session, no task."""
    app.STATE.update(console=None, paired=False, session=None, slots=[], user=None, entryId=None, title=None, accounts=[],
                     readyToUpload=False, exportDir=None, libedit=None)
    app.STATE.update(kw)
    app.JOB.update(status='idle', kind=None, stage=None, error=None, log=[])


def main():
    names = ['save%02d.dat' % i for i in range(1, 11)]
    if not all((SAVES / n).is_file() for n in names):
        check(False, 'the save copies engine\\testdata\\vehicles\\save01-10.dat are there (untracked test data)')
        return
    REAL = [(SAVES / n).read_bytes() for n in names]
    tmp = Path(tempfile.mkdtemp(prefix='axo-restore-test-'))
    keep = {k: getattr(app, k) for k in ('DATA', 'GT_DIR', 'CFG', 'AXO_TOKEN', 'documents_dir', 'probe_host', 'tz_guess_view',
                                         'read_slot', 'load_account', 'HISTORY_FILE')}
    srv = None
    try:
        app.DATA = tmp / 'data'
        app.DATA.mkdir(parents=True)
        app.GT_DIR = tmp / 'garlic-transfer'
        app.HISTORY_FILE = app.DATA / 'history.jsonl'
        app.CFG, app.AXO_TOKEN = {}, ''
        docs = tmp / 'docs'
        app.documents_dir = lambda: docs
        app.tz_guess_view = lambda host_id: None      # no time-zone work beside this test
        app.read_slot = slow_read_slot
        cons = {console(n)['host']: console(n) for n in range(1, 16)}
        app.probe_host = lambda host: dict(cons[host]) if host in cons else None
        fresh()

        srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        def post(path, body):
            req = urllib.request.Request('http://127.0.0.1:%d%s' % (port, path), data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
            t0 = time.monotonic()
            try:
                with op.open(req, timeout=60) as f:
                    return f.status, json.loads(f.read()), time.monotonic() - t0
            except urllib.error.HTTPError as e:
                return e.code, json.loads(e.read() or b'{}'), time.monotonic() - t0

        def state():
            t0 = time.monotonic()
            with op.open('http://127.0.0.1:%d/api/state' % port, timeout=60) as f:
                return json.loads(f.read()), time.monotonic() - t0

        def watch(busy):
            """GET /api/state every 0.1 s while busy() is true: (the slowest answer in s, was restoring seen, was a session
            shown before the end)."""
            worst, seen, early = 0.0, False, False
            while busy():
                st, dt = state()
                worst = max(worst, dt)
                seen = seen or st.get('restoring') is True
                early = early or (st['hasSession'] and busy())
                time.sleep(0.1)
            return worst, seen, early

        for _ in range(2):                          # the first state reads the catalog and this PC's network adapters once
            state()

        # ---------------------------------------------------------------------------------------- 0: control
        print('0. control: a read under LOCK (as 2.1.16 did) makes /api/state wait', flush=True)
        c0 = console(15)
        d0 = download(c0['hostId'], {s: REAL[i] for i, s in enumerate(SLOTS[:2])})
        app.STATE.update(console=dict(c0))
        GATE['delay'] = 1.0
        done = threading.Event()

        def under_lock():
            with app.LOCK:                          # 2.1.16: use_console held LOCK all through restore_session
                app.restore_session()
            done.set()
        threading.Thread(target=under_lock, daemon=True).start()
        time.sleep(0.2)
        st, dt = state()
        done.wait(60)
        check(dt > FAST and st['hasSession'] and app.STATE['session'] == str(d0),
              '0 control: with the read under LOCK, GET /api/state waited %.1f s (more than %.0f s) and came after it: this test sees the 2.1.16 hang' % (dt, FAST), (dt, st['hasSession']))

        # ---------------------------------------------------------------------------------------- A: Connect
        print('A. Connect with a slow read: the state answers at once', flush=True)
        fresh()
        ca = console(1)
        da = download(ca['hostId'], {s: REAL[i] for i, s in enumerate(SLOTS)})
        GATE['delay'] = 0.25
        n0 = len(GATE['calls'])
        code, st, dt = post('/api/console', {'host': ca['host']})
        check(code == 200 and dt < FAST and st['console']['hostId'] == ca['hostId'] and st['restoring'] is True and st['hasSession'] is False
              and restores(), 'A Connect answers at once (%.2f s): this PS5, no session yet, restoring' % dt, (code, dt, st.get('restoring'), st.get('hasSession')))
        worst, seen, early = watch(lambda: bool(restores()))
        check(worst < FAST and seen and not early, 'A GET /api/state answered within %.2f s all through the read (under %.0f s), said restoring, showed no half session' % (worst, FAST),
              (worst, seen, early))
        st, _ = state()
        sl = app.STATE['slots']
        check(st['hasSession'] and st['restoring'] is False and app.STATE['session'] == str(da) and sorted(s['file'] for s in sl) == sorted(SLOTS)
              and all(s['items'] for s in sl) and st['user'] == {'id': U1, 'name': 'VicePlayer'} and st['title'] == TITLE and st['readyToUpload'] is False
              and len(GATE['calls']) - n0 == 10 and logged('restored session ' + da.name),
              'A then the download is on the page: its 10 real saves read (rows and all), the PS5 user, nothing prepared; restoring off',
              (st['hasSession'], st['restoring'], len(sl), st.get('user'), len(GATE['calls']) - n0))

        # ---------------------------------------------------------------------------------------- B: auto_connect
        print('B. at start (auto_connect): the state answers at once', flush=True)
        fresh()
        cb = console(2)
        db_ = download(cb['hostId'], {s: REAL[4 + i] for i, s in enumerate(SLOTS[:3])})
        (app.DATA / 'last_console.json').write_text(json.dumps({'host': cb['host']}), 'utf-8')
        GATE['delay'] = 0.8
        t0 = time.monotonic()
        ac = threading.Thread(target=lambda: app.auto_connect(tries=1, wait=0), daemon=True)
        ac.start()
        ac.join(30)
        took = time.monotonic() - t0
        worst, seen, early = watch(lambda: bool(restores()))
        st, _ = state()
        check(took < FAST and worst < FAST and seen and not early, 'B auto_connect is done in %.2f s and GET /api/state answers within %.2f s while the read runs, restoring' % (took, worst),
              (took, worst, seen, early))
        check(st['hasSession'] and not st['restoring'] and app.STATE['session'] == str(db_) and len(app.STATE['slots']) == 3
              and app.STATE['console']['hostId'] == cb['hostId'] and logged('reconnected to ' + cb['name']),
              'B then the download is on the page, after the reconnect', (st['hasSession'], app.STATE['session'], len(app.STATE['slots'])))

        # ---------------------------------------------------------------------------------------- C: another PS5 wins
        print('C. Connect to another PS5 while the read runs: the other PS5 wins', flush=True)
        fresh()
        c1, c2 = console(3), console(4)
        dc = download(c1['hostId'], {s: REAL[i] for i, s in enumerate(SLOTS[:3])})
        GATE.update(delay=0.0, hold=threading.Event())
        gate = GATE['hold']
        GATE['entered'].clear()
        n0 = len(GATE['calls'])
        post('/api/console', {'host': c1['host']})
        GATE['entered'].wait(20)
        code, st2, dt = post('/api/console', {'host': c2['host']})
        mid = st2.get('restoring')
        gate.set()
        ok = wait_restores()
        st, _ = state()
        read = [c for c in GATE['calls'][n0:] if dc.name in c]
        check(code == 200 and ok and st['console']['hostId'] == c2['hostId'] and not st['hasSession'] and app.STATE['session'] is None
              and mid is False and not st['restoring'] and logged('the last download (%s) was not opened' % dc.name) and len(read) == 1,
              'C the other PS5 is the one in use, with no session of the first; the first read stopped after the save it was reading and is not on the page (log line)',
              (code, ok, st['console'], st['hasSession'], mid, len(read)))

        # ---------------------------------------------------------------------------------------- D: a download wins
        print('D. a download started while the read runs: the download wins', flush=True)
        fresh()
        c3 = console(5)
        dd = download(c3['hostId'], {s: REAL[i] for i, s in enumerate(SLOTS[:3])})
        GATE.update(delay=0.0, hold=threading.Event())
        gate = GATE['hold']
        GATE['entered'].clear()
        post('/api/console', {'host': c3['host']})
        GATE['entered'].wait(20)
        job0 = app.JOB['id']
        code, res, _ = post('/api/download', {})
        gate.set()
        ok = wait_restores()
        js = wait_job()
        check(code == 200 and ok and app.JOB['id'] == job0 + 1 and app.JOB['kind'] == 'download' and js in ('error', 'done')
              and app.STATE['session'] is None and logged('the last download (%s) was not opened' % dd.name) and not state()[0]['restoring'],
              'D the download task started and stays the page\'s (here it stops at once: no key); the read is not put on the page over it',
              (code, res, ok, app.JOB['kind'], js, app.STATE['session']))

        # ---------------------------------------------------------------------------------------- E: never two
        print('E. Connect pressed twice: one read goes on the page', flush=True)
        fresh()
        c4 = console(6)
        de = download(c4['hostId'], {s: REAL[i] for i, s in enumerate(SLOTS[:2])})
        GATE.update(delay=0.0, hold=threading.Event())
        gate = GATE['hold']
        GATE['entered'].clear()
        app.JOB['log'] = []
        post('/api/console', {'host': c4['host']})
        GATE['entered'].wait(20)                    # the first read waits at the gate
        post('/api/console', {'host': c4['host']})  # the second one reads and goes on the page
        end = time.monotonic() + 30
        while app.STATE['session'] is None and time.monotonic() < end:
            time.sleep(0.05)
        first_on = app.STATE['session']
        gate.set()
        ok = wait_restores()
        check(ok and first_on == str(de) and app.STATE['session'] == str(de) and len(logged('restored session ' + de.name)) == 1
              and len(logged('the last download (%s) was not opened' % de.name)) == 1 and len(app.STATE['slots']) == 2,
              'E the newer read is put on the page once; the older one, let go after it, is dropped (log): never two',
              (ok, first_on, [x['m'] for x in app.JOB['log']][-6:]))

        # ---------------------------------------------------------------------------------------- F: My saves copy
        print('F. My saves: a copy of this PS5 open with no PS5 stays open on Connect', flush=True)
        c5 = console(7)
        download(c5['hostId'], {s: REAL[i] for i, s in enumerate(SLOTS[:2])})
        work = app.DATA / 'consoles' / c5['hostId'] / 'sessions' / (time.strftime('%Y%m%d-%H%M%S') + '-my')
        work.mkdir(parents=True)
        (work / 'mysaves.json').write_text(json.dumps({'v': 1, 'host': c5['hostId'], 'root': '20261218-090000', 'mode': 'edit'}), 'utf-8')
        fresh(session=str(work), slots=[{'file': SLOTS[0], 'modified': True, 'items': [], 'changes': []}], readyToUpload=True,
              user={'id': U1, 'name': 'VicePlayer'})
        n0 = len(GATE['calls'])
        code, st, _ = post('/api/console', {'host': c5['host']})
        check(code == 200 and app.STATE['session'] == str(work) and app.STATE['readyToUpload'] is True and app.STATE['console']['hostId'] == c5['hostId']
              and not restores() and st['restoring'] is False and len(GATE['calls']) == n0 and logged('stays open for this PS5'),
              'F the copy stays open as it was, ready to send; no read of the last download starts', (code, app.STATE['session'], st.get('restoring')))

        # ---------------------------------------------------------------------------------------- G: as before
        print('G. as before: what is not opened, the decrypt that did not finish, a direct call', flush=True)
        for n, (what, kw) in enumerate((('older than RESTORE_HOURS', {'age': (app.RESTORE_HOURS + 1) * 3600}),
                                        ('uploaded already', {'extra': {'uploaded': ''}}),
                                        ('made with the Free key', {'extra': {'bridge.json': json.dumps({'key': 'abc/20260102-030405'})}}))):
            fresh()
            c = console(8 + n)
            download(c['hostId'], {SLOTS[0]: REAL[0]}, **kw)
            n0 = len(GATE['calls'])
            code, st, _ = post('/api/console', {'host': c['host']})
            check(code == 200 and st['restoring'] is False and not restores() and len(GATE['calls']) == n0 and app.STATE['session'] is None
                  and (what != 'made with the Free key' or logged('made with the Free key')),
                  'G a download %s: not opened, no read, restoring never on' % what, (code, st.get('restoring'), app.STATE['session']))
        fresh()
        c = console(11)
        dg = download(c['hostId'], {SLOTS[0]: REAL[0]}, decrypted=False)
        calls = []
        app.load_account = lambda sess, acc: calls.append((str(sess), acc.get('owner')))
        post('/api/console', {'host': c['host']})
        wait_restores()
        js = wait_job()
        check(app.STATE['session'] == str(dg) and app.STATE['slots'] == [] and app.STATE['user'] is None and len(app.STATE['accounts']) == 1
              and app.JOB['kind'] == 'account' and js == 'done' and calls == [(str(dg), U1)],     # (the task's start empties the log, as before)
              'G a download whose decrypt did not finish: its session and accounts, and the account task again (as before)',
              (app.STATE['session'], app.STATE['slots'], app.STATE['user'], app.STATE['accounts'], calls, app.JOB['kind'], js))
        app.load_account = keep['load_account']
        fresh()
        c = console(12)
        dh = download(c['hostId'], {SLOTS[0]: REAL[0], SLOTS[1]: REAL[1]})
        app.STATE.update(console=dict(c))
        app.restore_session()
        check(app.STATE['session'] == str(dh) and len(app.STATE['slots']) == 2 and not restores() and app.public_state()['restoring'] is False,
              'G restore_session() called directly (as older tests do) opens the last download before it returns', app.STATE['session'])
    finally:
        if srv is not None:
            srv.shutdown()
            srv.server_close()
        for g in (GATE.get('hold'),):
            if g is not None:
                g.set()
        wait_restores(30)
        for k, v in keep.items():
            setattr(app, k, v)
        shutil.rmtree(tmp, ignore_errors=True)


main()
print('%d/%d passed' % (len(PASSED), len(PASSED) + len(FAILED)))
sys.exit(1 if FAILED else 0)
