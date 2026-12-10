import os
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient

class SecurityTests(unittest.TestCase):
    def test_private_accounts(self):
        with tempfile.TemporaryDirectory() as root:
            os.environ['TAPIN_DATA_DIR'] = root
            os.environ['TAPIN_DB'] = str(Path(root) / 'test.sqlite3')
            os.environ['TAPIN_COOKIE_SECURE'] = '0'
            os.environ.pop('TAPIN_OWNER_USER_ID', None)
            import server
            headers = {'x-tapin-request': '1'}
            with TestClient(server.app) as a, TestClient(server.app) as b:
                self.assertEqual(a.get('/api/profile').status_code, 401)
                for client, name in [(a, 'player_one'), (b, 'player_two')]:
                    payload = {'username': name, 'password': 'test-password-12345'}
                    self.assertEqual(client.post('/api/signup', json=payload, headers=headers).status_code, 200)
                aid = a.get('/api/profile').json()['account_id']
                bid = b.get('/api/profile').json()['account_id']
                self.assertNotEqual(aid, bid)
                with server.closing(server.connect()) as db, db:
                    db.execute('INSERT INTO clips VALUES (?,?,?,?,?,NULL)', ('privateclip', aid, 'clip.mp4', 'private.mp4', 1))
                self.assertEqual(len(a.get('/api/profile').json()['clips']), 1)
                self.assertEqual(b.get('/api/profile').json()['clips'], [])
                self.assertEqual(b.get('/api/clips/privateclip/video').status_code, 404)
                self.assertEqual(b.delete('/api/clips/privateclip', headers=headers).status_code, 404)
                self.assertEqual(b.get('/api/admin/analytics').status_code, 403)
                for invalid in ('', 'not-an-account', 'é' * 32):
                    os.environ['TAPIN_OWNER_USER_ID'] = invalid
                    self.assertEqual(a.get('/api/admin/analytics').status_code, 403)
                os.environ['TAPIN_OWNER_USER_ID'] = aid
                self.assertEqual(a.get('/api/admin/analytics').status_code, 200)
                self.assertEqual(b.get('/api/admin/analytics').status_code, 403)
                self.assertEqual(a.post('/api/logout').status_code, 403)
                self.assertEqual(a.post('/api/logout', headers=headers).status_code, 200)
                self.assertEqual(a.get('/api/profile').status_code, 401)

if __name__ == '__main__':
    unittest.main()
