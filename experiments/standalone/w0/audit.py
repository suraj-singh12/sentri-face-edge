"""Controlled activity classification & SQLCipher checks. Disposable source account only."""
from contextlib import closing
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import sys
import tempfile
import threading

from sentriface import api_server
from sentriface.auth import SESSION_IDLE_MINUTES
from sentriface.secure_storage import connect_database

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[2] / 'tests'))
from test_one_window_auth import owner, login, request, OWNER_PASSWORD  # noqa: E402

window = 'w0-test-window'
with tempfile.TemporaryDirectory(prefix='sfe-audit-') as temp:
    server = api_server.create_server(port=0, data_dir=Path(temp) / 'library', runtime='dev')
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        owner(server)
        cookie, _ = login(server, 'owner', OWNER_PASSWORD, window=window)
        session = next(iter(server.auth._sessions.values()))
        date = datetime.now(timezone.utc)
        stamp = date - timedelta(minutes=SESSION_IDLE_MINUTES-1)
        results = {}
        for path in ('/api/auth/status', '/api/auth/window', '/api/backups'):
            session.last_seen_at = stamp
            status = (request(server, 'POST', path, {'action': 'heartbeat'}, window=window, cookie=cookie)
                      if path.endswith('window') else request(server, 'GET', path, window=window, cookie=cookie))
            assert status[0] == 200
            results[path] = session.last_seen_at != stamp
        assert results == {'/api/auth/status': False, '/api/auth/window': False, '/api/backups': True}
        # More restrictive lab classification. A new process gets the original set.
        api_server.PASSIVE_AUTH_ENDPOINTS.add('/api/backups')
        session.last_seen_at = stamp
        assert request(server, 'GET', '/api/backups', cookie=cookie, window=window)[0] == 200
        assert session.last_seen_at == stamp
        session.last_seen_at = date - timedelta(minutes=SESSION_IDLE_MINUTES+1)
        assert request(server, 'GET', '/api/profile', cookie=cookie, window=window)[0] == 401
        auth = server.auth
        assert auth.database_key and server.server_address[0] == '127.0.0.1'
        with closing(connect_database(auth.db_path, auth.database_key)) as db:
            version = db.execute('PRAGMA cipher_version').fetchone()[0]
            assert db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
            assert db.execute('SELECT COUNT(*) FROM app_users').fetchone()[0] == 1
        print(json.dumps(dict(idle_minutes=SESSION_IDLE_MINUTES, original_touch=results, expired=401,
                              passive_backup_touch=False, cipher=version, integrity='ok', users=1)))
    finally:
        server.shutdown()
        server.server_close()
        thread.join(5)
