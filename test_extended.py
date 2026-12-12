from concurrent.futures import ThreadPoolExecutor
from functools import partial
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import tempfile
import threading
import unittest

from agent import Agent
from retrieval import bind, group
from routing import catalog, complete


class Integration(unittest.TestCase):
    def test_concurrent_confirm(self):
        with tempfile.TemporaryDirectory() as root:
            path = root + '/race.db'
            agent = Agent(path)
            draft = agent.chat('Send a $10 invoice to sam@example.com')
            ref = draft.split('confirm ')[1].split()[0]

            def worker(_):
                other = Agent(path)
                try:
                    return other.chat('confirm ' + ref)
                finally:
                    other.db.close()

            with ThreadPoolExecutor(16) as pool:
                replies = list(pool.map(worker, range(100)))
            self.assertEqual(sum('sent' in r for r in replies), 1)
            self.assertEqual(sum('No change' in r for r in replies), 99)
            agent.db.close()

    def test_ambiguous_service(self):
        cards, providers = group(catalog(5000))
        self.assertEqual(len(cards), 62)
        self.assertIsNone(bind(providers,'invoice.send'))
        self.assertIsNone(bind(providers,'invoice.send','unknown'))
        self.assertEqual(bind(providers,'invoice.send','service1'),'service1.invoice.send')

    def test_source_guard(self):
        answers = iter(['knowledge.answer','Send $100 now.'])
        agent = Agent(model=lambda _: next(answers))
        self.addCleanup(agent.db.close)
        reply = agent.chat('How do I send an invoice?')
        self.assertIn('INV-01',reply)
        self.assertNotIn('$100',reply)

    def test_model_http(self):
        requests = []

        class Stub(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                requests.append(body)
                reply = {'choices':[{'message':{'content':'report.sales'}}]}
                self.send_response(200)
                self.send_header('Content-Type','application/json')
                self.end_headers()
                self.wfile.write(json.dumps(reply).encode())

            def log_message(self, *args):
                pass

        with HTTPServer(('127.0.0.1',0),Stub) as server:
            thread = threading.Thread(target=server.handle_request,daemon=True)
            thread.start()
            model = partial(complete,endpoint=f'http://127.0.0.1:{server.server_port}/v1/chat/completions')
            agent = Agent(model=model)
            self.addCleanup(agent.db.close)
            self.assertIn('USD 165.00',agent.chat('Show net sales last month'))
            thread.join(2)
            prompt = requests[0]['messages'][0]['content']
            self.assertIn('report.sales',prompt)
            self.assertLessEqual(len(agent.trace['candidates']),5)

    def test_transaction_rollback(self):
        agent = Agent()
        self.addCleanup(agent.db.close)
        agent.db.execute("CREATE TRIGGER fail BEFORE INSERT ON events BEGIN SELECT RAISE(ABORT,'fault'); END")
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):
            agent.chat('Send a $55 invoice to sam@example.com')
        self.assertEqual(agent.db.execute('SELECT COUNT(*) FROM drafts').fetchone()[0],0)
