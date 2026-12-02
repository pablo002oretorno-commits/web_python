import importlib.util
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(importlib.util.find_spec('flask'), 'Flask não instalado')
class WebTests(unittest.TestCase):
    def setUp(self):
        from app import create_app
        from werkzeug.security import generate_password_hash
        self.temp = tempfile.TemporaryDirectory()
        folder = Path(self.temp.name)
        self.app = create_app({'TESTING': True, 'DATABASE_URL': 'sqlite:///' + str(folder / 'test.db'), 'UPLOAD_FOLDER': folder / 'uploads', 'ADMIN_PASSWORD_HASH': generate_password_hash('teste-123')})
        self.app.test_cli_runner().invoke(args=['init-db'])
        self.client = self.app.test_client()

    def tearDown(self):
        self.app.extensions['db_session'].kw['bind'].dispose()
        self.temp.cleanup()

    def token(self):
        with self.client.session_transaction() as session:
            return session['csrf']

    def test_catalog_and_admin_crud(self):
        self.assertEqual(self.client.get('/').status_code, 200)
        self.assertEqual(self.client.get('/produto/novo').status_code, 302)
        self.assertEqual(self.client.post('/login', data={}).status_code, 400)
        self.client.get('/login')
        response = self.client.post('/login', data={'csrf_token': self.token(), 'password': 'teste-123'})
        self.assertEqual(response.status_code, 302)
        self.client.get('/produto/novo')
        response = self.client.post('/produto/novo', data={'csrf_token': self.token(), 'name':'Teclado', 'price':'99.90','stock':'3'})
        self.assertEqual(response.status_code, 302)
        path = response.location
        self.assertIn(b'Teclado', self.client.get(path).data)
        self.assertIn(b'Teclado', self.client.get('/?q=Teclado').data)
        self.assertEqual(self.client.get(path+'/editar').status_code, 200)
        self.assertEqual(self.client.post(path+'/editar', data={'csrf_token':self.token(),'name':'Mouse','price':'50','stock':'4'}).status_code, 302)
        self.assertIn(b'Mouse', self.client.get(path).data)
        self.assertEqual(self.client.get(path+'/excluir').status_code, 200)
        self.assertEqual(self.client.post(path+'/excluir', data={'csrf_token':self.token()}).status_code, 302)
        self.assertEqual(self.client.get(path).status_code, 404)