"""Offline chat harness. A local transaction models the provider boundary."""
import argparse
import json
import re
import sqlite3
import uuid
from datetime import date
from pathlib import Path
from contracts import report, DRAFT, EMAIL
from retrieval import Hybrid, Diversified
from routing import catalog, complete, select

DOCS = json.loads(Path(__file__).with_name('guides.json').read_text(encoding='utf8'))
GUIDES = Hybrid((key, value[0]) for key, value in DOCS.items())


def offline_route(query, index):
    """Give explicit speech acts priority over overlapping operation labels."""
    q = query.lower()
    if DRAFT.fullmatch(query) and 'invoice.send' in index.cards:
        return 'invoice.send'
    if re.search(r'\b(tools?|capabilities|operations|last request|request status|history)\b|what can you do', q):
        return 'system.search'
    if re.fullmatch(r'what (is|are) (net|gross) sales[?]?', q):
        return 'knowledge.answer'
    if re.search(r'^(how (?:do|can|should|to|would)|why|explain|guide|help)|\b(policy|instructions|manual|documentation)\b', q):
        return 'knowledge.answer'
    if re.search(r'\b(sales?|revenue|turnover|sell|sold|takings|income)\b', q):
        return 'report.sales'
    if re.search(r'\b(disputes?|chargebacks?|claims?)\b', q):
        return 'dispute.list'
    return select(index, query)


def answer(q, model):
    query = re.sub(r'(?i)\b(how|do|to|an|the|what|is|are|for|in|can|my|why|explain)\b','', q)
    hits = GUIDES.rank(query)
    if not hits:
        return 'miss', 'No matching guide.'
    key = hits[0][0]
    if key.startswith('INV') and not re.search(r'(?i)\b(send|issue|email|delete|remove|erase|cancel|void)\b',q):
        return 'miss', 'No matching guide. Specify sending, cancelling or deleting.'
    passage = DOCS[key][1]
    if model:
        try:
            quote = model('Copy one relevant complete sentence verbatim from this source. '
                          + json.dumps([q, passage]))
            if quote in re.split(r'(?<=\.) ', passage):
                passage = quote
        except (OSError, ValueError, KeyError, IndexError, TypeError):
            pass
    return 'ok', f'[{key}] {passage}'


class Agent:
    def __init__(self, path=':memory:', actor='demo', today=None, model=None, write=True):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.actor, self.today, self.model, self.write = actor, today or date.today(), model, write
        self.index = Diversified((n, c) for n, c in catalog() if write or n != 'invoice.send')
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS drafts(
                id TEXT PRIMARY KEY, actor TEXT, cents INTEGER, email TEXT, state TEXT);
            CREATE TABLE IF NOT EXISTS events(
                seq INTEGER PRIMARY KEY, actor TEXT, route TEXT, status TEXT,
                candidates TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE UNIQUE INDEX IF NOT EXISTS pending ON drafts(actor) WHERE state='pending';
        """)

    def chat(self, text):
        self.trace = {'status':'invalid'}
        q = ' '.join(text.split())
        if not q or len(q) > 500:
            return 'Enter 1–500 characters.'
        hits = self.index.rank(q)
        self.trace = {'candidates': [name for name, _ in hits]}
        try:
            if re.search(r"(?i)^(?:please )?(?:never|do not|don't|don’t) ", q):
                route = None
            elif re.fullmatch(EMAIL, q) or q.lower().startswith(('confirm ', 'cancel ')):
                route = 'invoice.send' if self.write else None
            elif self.model:
                route = select(self.index, q, self.model)
            else:
                route = offline_route(q, self.index)
            # Keep network calls outside the SQLite writer lock.
            evidence = answer(q, self.model) if route == 'knowledge.answer' else None
        except (OSError, ValueError, KeyError, IndexError, TypeError):
            self.trace.update(status='model_error')
            return 'Selector unavailable. No action taken.'
        self.db.execute('BEGIN IMMEDIATE')
        try:
            status, result = evidence or self.run(route, q)
            self.trace.update(route=route, status=status)
            if route != 'system.search':
                self.db.execute('INSERT INTO events(actor,route,status,candidates) VALUES(?,?,?,?)',
                                (self.actor, route, status, json.dumps(hits)))
            self.db.commit()
            return result
        except Exception:
            self.db.rollback()
            raise

    def run(self, route, q):
        lower = q.lower()
        if route == 'system.search':
            if re.search(r'\b(last|status|history)\b', lower):
                row = self.db.execute('SELECT route,status FROM events WHERE actor=? ORDER BY seq DESC LIMIT 1',
                                      (self.actor,)).fetchone()
                return 'ok', f'{row[0] or "unresolved"} / {row[1]}' if row else 'No prior request.'
            names = [n for n in self.index.cards if 'invoice' not in lower or n.startswith('invoice.')]
            return 'ok', 'Catalog (includes design-only entries) — ' + ', '.join(names)
        if route == 'report.sales':
            return report(self.today, lower)
        if route == 'dispute.list' and re.search(r'\b(disputes?|claims?|chargebacks?)\b', lower) and re.search(r'\b(open|active|unresolved|pending|outstanding)\b', lower):
            if re.search(r'\b(closed|inactive|resolved|except|excluding|not|last|yesterday)\b', lower):
                return 'clarify', 'Only currently open cases for one customer are available.'
            ids = re.findall(r'\buser_\d+\b', lower)
            if len(ids) != 1 or ids[0] not in ('user_123','user_456'):
                return 'clarify', 'Provide one linked user ID.'
            cases = [('D-17','user_123','open'), ('D-18','user_456','closed')]
            matches = [i for i, user, state in cases if user == ids[0] and state == 'open']
            return 'ok', 'Open disputes (fixture) — ' + (', '.join(matches) or 'none')
        if route == 'invoice.send' and self.write:
            return self.invoice(q)
        return 'clarify', 'No action. Clarify the request or try a supported demo workflow.'

    def invoice(self, q):
        row = self.db.execute("SELECT id,cents,email FROM drafts WHERE actor=? AND state='pending'",
                              (self.actor,)).fetchone()
        command = re.fullmatch(r'(confirm|cancel) ([a-f0-9]{12})', q.lower())
        if not command and q.lower().startswith(("confirm ", "cancel ")):
            return "blocked", "Invalid reference. No change."
        if command:
            action, ref = command.groups()
            if not row or row[0] != ref or (action == 'confirm' and not row[2]):
                return 'blocked', 'No matching actionable draft. No change.'
            state = 'sent' if action == 'confirm' else 'cancelled'
            self.db.execute('UPDATE drafts SET state=? WHERE id=? AND actor=?', (state, ref, self.actor))
            return state, f'{ref} {state} (simulation only)'
        match = DRAFT.fullmatch(q)
        if row and not row[2] and re.fullmatch(EMAIL, q):
            ref, cents, _ = row
            email = q
            self.db.execute('UPDATE drafts SET email=? WHERE id=?', (email, ref))
        elif row:
            return 'pending', f'Finish the current draft or type cancel {row[0]}.'
        elif match:
            before, after, email = match.groups()
            amount = re.sub(r'(?i)^(USD ?|\$)', '', before or after)
            dollars, _, fraction = amount.partition('.')
            cents = int(dollars)*100 + int(fraction.ljust(2,'0'))
            if not cents:
                return 'blocked', 'Amount must be positive.'
            ref = uuid.uuid4().hex[:12]
            self.db.execute("INSERT INTO drafts VALUES(?,?,?,?,'pending')", (ref,self.actor,cents,email))
        else:
            return 'clarify', 'Use “Send an invoice for $50 to name@example.com”.'
        if not email:
            return 'pending', f'Who should receive USD {cents/100:.2f}? Enter an email or cancel {ref}.'
        return 'review', f'Draft USD {cents/100:.2f} to {email}. Type confirm {ref} or cancel {ref}.'


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', action='store_true')
    parser.add_argument('--db', default='demo.db')
    parser.add_argument('--trace', action='store_true')
    args = parser.parse_args()
    agent = Agent(args.db, model=complete if args.model else None)
    print('Simulation only • enter quit to exit')
    while True:
        try:
            query = input('You > ')
        except EOFError:
            break
        if query == 'quit':
            break
        print(agent.chat(query))
        if args.trace:
            print(json.dumps(agent.trace))
