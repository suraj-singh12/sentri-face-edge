"""Synthetic W0 lab only. Use a disposable user, native key store and display."""
import argparse
import base64
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

import psutil
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from lab import lab  # noqa: E402
from measure import fixture  # noqa: E402

clock = time.monotonic
WIN = sys.platform == 'win32'
MAC = sys.platform == 'darwin'


def save(record):
    line = json.dumps(record, separators=(',', ':'))
    print('W0', line, flush=True)
    with (out / 'records.jsonl').open('a', encoding='utf8') as f:
        print(line, file=f)


def digest(file):
    with open(file, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


class Watch:
    def __init__(self):
        self.roots = []
        self.seen = set()
        self.roles = set()
        self.stopped = threading.Event()
        self.net = {}
        self.nonlocal_services = set()
        self.phase = 'startup'
        self.peak = self.gaps = 0
        self.thread = threading.Thread(target=self.monitor, daemon=True)

    def attach(self, pid):
        self.roots.append(psutil.Process(pid))

    def sample(self, network=False):
        rss = cpu = count = pss = denied = 0
        for root in self.roots.copy():
            try:
                self.seen.update([root, *root.children(recursive=True)])
            except psutil.Error:
                continue
        for proc in self.seen.copy():
            try:
                if not proc.is_running() or proc.status() == psutil.STATUS_ZOMBIE:
                    continue
                count += 1
                times = proc.cpu_times()
                cpu += times.user + times.system
                rss += proc.memory_info().rss
                if sys.platform == 'linux':
                    pss += proc.memory_full_info().pss
                if network:
                    role = next((s[7:] for s in proc.cmdline() if s.startswith('--type=')), '')
                    self.roles.add(proc.name() + (':' + role if role.isalpha() or role.replace('-', '').isalpha() else ''))
                    n = self.net.setdefault(self.phase, [0, 0, 0, 0, 0])
                    try:
                        for c in proc.net_connections('inet'):
                            if c.raddr:
                                if c.raddr.ip not in ('127.0.0.1', '::1'):
                                    self.nonlocal_services.add((proc.name(), c.type.name, c.raddr.port))
                                n[0 if c.raddr.ip in ('127.0.0.1', '::1') else 4 if c.raddr.port == 53 else 1] += 1
                            elif c.status == 'LISTEN' and c.laddr.ip not in ('127.0.0.1', '::1'):
                                n[2] += 1
                    except (psutil.Error, OSError):
                        n[3] += 1
            except psutil.NoSuchProcess:
                continue
            except (psutil.AccessDenied, OSError):
                denied += 1
        self.gaps = max(self.gaps, denied)
        mib = round(rss / 2**20)
        self.peak = max(self.peak, mib)
        return dict(rss=mib, pss=round(pss / 2**20) or None, n=count, cpu=round(cpu, 3), denied=denied)

    def monitor(self):
        while not self.stopped.is_set():
            self.sample(True)
            self.stopped.wait(.25)

    def finish(self, data):
        self.stopped.set()
        self.thread.join(5)
        time.sleep(1)
        data.update(live=self.sample()['n'], peak=self.peak, gaps=self.gaps,
                    sockets=self.net, roles=sorted(self.roles), nonlocalServices=sorted(self.nonlocal_services))
        if data['live']:
            time.sleep(4)
            data['live5'] = self.sample()['n']


def idle(tree, data):
    tree.phase = 'idle'
    time.sleep(1)
    before = tree.sample()
    started = clock()
    time.sleep(5)
    after = tree.sample()
    data.update(idle=after)
    if before['n'] == after['n'] and after['cpu'] >= before['cpu']:
        data['core'] = round(100 * (after['cpu'] - before['cpu']) / (clock() - started), 1)


def browser(env, file, tree, data, pw):
    script = (HERE.parent / 'journey.js').read_text(encoding='utf8')
    png = base64.b64encode(file.read_bytes()).decode('ascii')
    existing = set(psutil.Process().children(recursive=True))
    start = clock()
    cmd = [sys.executable, '-I', HERE.parent / 'sidecar.py']
    if args.bundle:
        resources = args.electron.parent / 'resources'
        prefix = resources / 'python'
        cmd = [prefix / ('python.exe' if WIN else 'bin/python3.12'), '-I', '-S', '-B', resources / 'app/staged.py']
        env = dict(env, SFE_BUNDLE=str(prefix), SFE_UI=str(HERE.parents[2] / 'src/sentriface/ui_static'))
        if not WIN:
            env['LD_LIBRARY_PATH'] = str(prefix / 'lib')
    with subprocess.Popen([*cmd, '--browser-baseline'],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env) as backend:
        tree.attach(backend.pid)
        try:
            port = json.loads(backend.stdout.readline())['port']
            data['ready'] = round(1000 * (clock() - start))
            browser = pw.chromium.launch(executable_path=args.chrome, headless=False,
                chromium_sandbox=True, args=['--window-size=1280,900'])
            try:
                data['version'] = browser.version
                page = browser.new_page(viewport={'width': 1280, 'height': 900})
                data['shown'] = round(1000 * (clock() - start))
                for p in set(psutil.Process().children(recursive=True)) - existing:
                    if p.ppid() in {q.pid for q in existing}:
                        tree.attach(p.pid)
                assert len(tree.roots) >= 2
                page.goto(f'http://127.0.0.1:{port}/', timeout=20000)
                data['screen'] = page.evaluate(script, 'gate')
                data['gate'] = round(1000 * (clock() - start))
                tree.phase = 'login'
                page.evaluate(script, 'login')
                data['login'] = round(1000 * (clock() - start))
                idle(tree, data)
                time.sleep(1)
                tree.phase = 'navigate'
                data['navigate'] = page.evaluate(script, 'navigate')
                tree.phase = 'upload'
                data['upload'] = page.evaluate('png => (' + script + ')("upload",png)', png)
                data['active'] = tree.sample()
                if data['mode'] == 'browser-stress':
                    actions = (HERE / 'actions.js').read_text(encoding='utf8')
                    data['series'] = []
                    for _ in range(59):
                        page.evaluate(actions, 'clear')
                        latency = page.evaluate('png => (' + script + ')("upload",png)', png)
                        data['series'].append([latency, tree.sample()])
                        time.sleep(.45)
                    time.sleep(15)
                    data['series'].append([True, tree.sample()])
                else:
                    time.sleep(.45)
                tree.phase = 'shutdown'
                close = clock()
            finally:
                browser.close()
        finally:
            backend.stdin.close()
            assert backend.wait(timeout=20) == 0
        data['close'] = round(1000 * (clock() - close))


def desktop(env, file, tree, data, mode):
    root = file.parent
    trace = root / 'events.ndjson'
    # The first focus recheck can briefly expose Sign in on an empty library.
    marker = root / 'expect-setup'
    if (root / 'library' / 'sentriface.db').exists():
        marker.unlink(missing_ok=True)
    else:
        marker.touch()
    trace.write_bytes(b'')
    cmd = [args.electron] if args.bundle else [args.electron, HERE / 'check.cjs']
    if args.bundle:
        env = {k: v for k, v in env.items() if not k.upper().startswith(('PYTHON', 'NODE_', 'VIRTUAL_ENV', 'ELECTRON_'))}
        env['PATH'] = env.pop('W0_SAFE_PATH')
        env.pop('LD_LIBRARY_PATH', None)
        env.pop('SFE_UI', None)
        env.pop('SFE_PYTHON', None)
    start = time.time_ns() // 1000000
    with (root/'shell-errors').open('wb') as err:
        proc = subprocess.Popen(cmd, env=dict(env, SFE_CHECK=mode), cwd=root, stdout=subprocess.DEVNULL,
                                stderr=err)
    tree.attach(proc.pid)
    end = clock() + (165 if mode in ('idle', 'stress') else 55)
    closed = None
    offset = 0
    backend = None
    handle = None
    try:
        while True:
            if clock() > end:
                raise TimeoutError()
            lines = trace.read_bytes().split(b'\n')[:-1]
            for line in lines[offset:]:
                offset += 1
                event = json.loads(line)
                name, value, at = event['event'], event.get('value'), event['at']
                if name == 'phase':
                    tree.phase = data['stage'] = value
                elif name == 'pid':
                    backend = value
                elif name in ('ready', 'created', 'shown', 'gate', 'login'):
                    data[name] = at - start
                    if name == 'created':
                        handle = int.from_bytes(bytes.fromhex(value), 'little')
                    if name == 'gate':
                        data['screen'] = value
                        if mode == 'movie' and WIN:
                            from windows import movie
                            threading.Thread(target=movie, args=(handle, proc.pid, out), daemon=True).start()
                        if mode == 'parent':
                            proc.kill()
                        elif mode == 'backend':
                            child = psutil.Process(backend)
                            assert child.ppid() == proc.pid
                            child.kill()
                    if name == 'login' and mode == 'bench':
                        idle(tree, data)
                elif name == 'screen':
                    shutil.copyfile(root / (value + '.png'), out / (value + '.png'))
                    if value == 'workspace' and os.environ.get('SFE_PRIVATE_XVFB') == '1':
                        subprocess.run(['import', '-window', 'root', out / 'native.png'], check=True)
                    if WIN and value == 'workspace':
                        from windows import capture
                        try:
                            capture(handle, proc.pid, out)
                            data['native'] = True
                        except Exception as exc:
                            data['native'] = type(exc).__name__
                elif name == 'picker':
                    from picker import choose
                    choose(proc.pid, value, file)
                elif name == 'response':
                    if mode not in ('repeat', 'stress') or value[1] >= 400:
                        data.setdefault('responses', []).append(value)
                elif name in ('repeat', 'settled'):
                    data.setdefault('series', []).append([value, tree.sample()])
                elif name == 'closing':
                    closed = at
                elif name == 'ended':
                    if closed:
                        data['drain'] = at - closed
                else:
                    data[name] = value if value is not None else True
                    if name == 'upload':
                        data['active'] = tree.sample()
            if proc.poll() is not None and len(lines) == len(trace.read_bytes().split(b'\n')) - 1:
                break
            time.sleep(.02)
        data['code'] = proc.returncode
        if 'gate' not in data:
            diag = (root/'shell-errors').read_bytes().lower()
            data['diagnostic'] = [word for word in ('sandbox', 'zygote', 'permission denied', 'gpu', 'display',
                'namespace', 'not permitted', 'uncaught exception', 'failed to load') if word.encode() in diag]
        if closed:
            data['close'] = time.time_ns() // 1000000 - closed
        if mode == 'screen' and (root / 'startup.png').exists():
            shutil.copyfile(root / 'startup.png', out / 'startup.png')
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=10)
        if backend:
            try:
                child = psutil.Process(backend)
                if child.is_running():
                    for _ in range(120):
                        if not child.is_running() or child.status() == psutil.STATUS_ZOMBIE:
                            break
                        time.sleep(.1)
                    else:
                        raise psutil.TimeoutExpired(12)
            except psutil.NoSuchProcess:
                pass
            except psutil.TimeoutExpired:
                data['orphan'] = True
                if child in tree.seen:
                    child.kill()


def trial(env, mode, i=1, pw=None):
    file = fixture(env, 91 if mode == 'reference' else i)
    (file.parent / 'error-classes').unlink(missing_ok=True)
    (file.parent / 'log-counts').unlink(missing_ok=True)
    data = dict(mode=mode, trial=i, bundle=args.bundle)
    tree = Watch()
    tree.thread.start()
    try:
        if mode in ('browser', 'browser-stress'):
            browser(env, file, tree, data, pw)
        else:
            desktop(env, file, tree, data, mode)
    except Exception as error:
        data['error'] = type(error).__name__
        import traceback
        data['line'] = [(Path(frame.filename).name, frame.lineno) for frame in traceback.extract_tb(error.__traceback__)[-4:]]
    finally:
        tree.finish(data)
    audit = file.parent / 'log-counts'
    if audit.exists():
        data['logCheck'] = json.loads(audit.read_text())
    diag = file.parent / 'error-classes'
    if diag.exists():
        data['exceptions'] = [json.loads(line) for line in diag.read_text().splitlines()[:3]]
    db = file.parent / 'library' / 'sentriface.db'
    if db.exists():
        with db.open('rb') as f:
            data['opaque'] = f.read(16) != b'SQLite format 3\x00'
        db.rename(db.with_suffix('.probe')).rename(db)
    files = [f for f in (file.parent / 'profile').rglob('*') if f.is_file()]
    data['profileFiles'] = len(files)
    data['residue'] = {label: sum(f.stat().st_size for f in files if label in str(f.relative_to(file.parent)))
                       for label in ['Cache', 'Local Storage', 'Cookies', '.dmp']}
    data['dataChars'] = len(str(db.parent))
    save(data)
    return data


def main():
    save(dict(system=platform.platform(), cpu=platform.processor(), ram=psutil.virtual_memory().total,
              cores=os.cpu_count(), arch=platform.machine(), python=platform.python_version(),
              revision=os.environ.get('GITHUB_SHA', 'local'), bundle=args.bundle))
    with ExitStack() as stack:
        def fresh():
            parent = Path(stack.enter_context(tempfile.TemporaryDirectory())) / ('W0' if args.short else 'SentriFace É W0 ' + 'x'*46)
            parent.mkdir()
            env = stack.enter_context(lab(parent))
            env['SFE_UI'] = str(args.ui.resolve())
            return env
        env = fresh()
        if args.tests:
            with socket.socket() as occupied:
                try:
                    occupied.bind(('127.0.0.1', 8765))
                    occupied.listen()
                except OSError as error:
                    import errno
                    if error.errno != errno.EADDRINUSE:
                        raise
                    save(dict(default_port='already in use, untouched'))
                for mode in args.tests.split(','):
                    if mode == 'picker' and MAC:
                        continue
                    if mode == 'browser-stress':
                        with sync_playwright() as driver:
                            data = trial(fresh(), mode, pw=driver)
                    else:
                        data = trial(env, mode)
                    if 'gate' not in data and mode != 'timeout':
                        raise RuntimeError('No usable gate, stopping this suite')
        if args.cycles:
            for i in range(args.cycles):
                if not trial(env, 'cycle', i+1).get('login'):
                    raise RuntimeError('Restart failed')
        if args.rounds:
            labs = {'bench': fresh(), 'browser': fresh()}
            pw = stack.enter_context(sync_playwright())
            for i in range(args.rounds):
                for mode in list(labs)[::1 if i % 2 == 0 else -1]:
                    data = trial(labs[mode], mode, i+1, pw)
                    if not data.get('upload'):
                        raise RuntimeError('Pair incomplete')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('electron', type=Path)
    parser.add_argument('ui', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--tests', default='')
    parser.add_argument('--rounds', type=int, default=0)
    parser.add_argument('--cycles', type=int, default=0)
    parser.add_argument('--short', action='store_true')
    parser.add_argument('--bundle', action='store_true')
    parser.add_argument('--chrome', default='/usr/lib/chromium/chromium')
    args = parser.parse_args()
    args.electron = args.electron.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    main()
