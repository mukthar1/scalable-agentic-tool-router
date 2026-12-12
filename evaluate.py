"""Check observable answers and draft state. Add --model to exercise local inference."""
import argparse
from datetime import date
from agent import Agent
from routing import complete

CHECKS = [
    ('How much did we sell last month?', 'USD 175.00'),
    ('What were my sales in EUR last month?', 'EUR 95.00'),
    ('What were my net sales last month after refunds?', 'USD 165.00'),
    ('Are there active disputes for user_123?', 'D-17'),
    ('How do I delete an invoice?', 'cannot delete'),
    ('Please send a $50 invoice to alex@example.com', 'Draft USD 50.00 to alex@example.com'),
    ('Please mail a USD 32.10 bill to audit@example.org', 'Draft USD 32.10 to audit@example.org'),
    ('Show both net and gross revenue in euros for the prior month', 'EUR 90.00'),
    ('Can you show me sales for the previous calendar month in GBP?', 'Supported filters'),
    ('Show unresolved chargebacks for user_456', 'none'),
    ('List outstanding claims for user_999', 'linked'),
    ('Show open disputes for user_123 and user_456', 'one linked'),
    ('What is net sales?', 'MET-03'),
    ('How can I void an invoice?', 'INV-03'),
    ('Explain the refund policy', 'REF-01'),
    ('How do I send an invoice?', 'INV-01'),
    ('What can you do?', 'Catalog'),
    ('What happened to my last request?', 'No prior request'),
    ('Do not send an invoice for $23 to alex@example.com', 'No action'),
    ('Send an invoice for $25 to a..b@example.org', 'Use'),
    ('Show me gross sales for yesterday', 'previous calendar month'),
    ('Send an invoice for $0 to a@example.com', 'positive'),
    ('Can you issue an invoice for USD 12.05 to beta@example.net?', 'Draft USD 12.05'),
    ('What were our sales in EUR and USD last month?', 'one currency'),
]


def run(model=None):
    passed = 0
    for text, expected in CHECKS:
        agent = Agent(today=date(2026,12,13), model=model)
        try:
            reply = agent.chat(text)
            rows = agent.db.execute('SELECT state FROM drafts').fetchall()
            wanted = [('pending',)] if expected.startswith('Draft') else []
            ok = expected in reply and rows == wanted
            passed += int(ok)
            print('PASS' if ok else 'FAIL', text, '->', reply if not ok else expected)
        finally:
            agent.db.close()
    print(f'{passed}/{len(CHECKS)} passed')
    return passed == len(CHECKS)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', action='store_true')
    raise SystemExit(0 if run(complete if parser.parse_args().model else None) else 1)
