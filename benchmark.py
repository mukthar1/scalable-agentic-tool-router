"""Evaluate candidate retrieval before any policy shortcut or model call."""
import csv
import statistics
import time
from routing import Index, catalog

CASES = {
    'invoice.send': ['Send an invoice for $50 to', 'Email my client a bill', 'deliver an invoice',
                     'forward the billing statement', 'issue a bill to Lee'],
    'report.sales': ['What was my total sales volume last month?', 'show gross revenue',
                     'how much did we sell?', 'monthly turnover', 'sales report'],
    'dispute.list': ['Is there a dispute open from user_123?', 'any active claims?',
                     'show chargebacks', 'pending cases for user_456', 'list disputes'],
    'system.search': ['What tools are available for managing invoices?', "What’s the status of my last request?",
                      'find supported operations', 'show request history', 'what can you do?'],
    'knowledge.answer': ['How do I send an invoice?', 'explain the refund policy', 'find the manual',
                         'where are your instructions?', 'walk me through billing'],
    'invoice.cancel': ['cancel invoice', 'void this bill'],
    'subscription.cancel': ['cancel subscription', 'stop recurring payments'],
    'capture.refund': ['refund capture', 'reverse this charge'],
    'order.get': ['get order', 'look up my purchase'],
    'webhook.create': ['create webhook', 'register callback'],
}


def experiment():
    from retrieval import Hybrid, group, Diversified
    print('entries strategy top1 top5 total p95_ms')
    with open('results.csv','w',newline='',encoding='utf8') as out:
        writer = csv.writer(out)
        writer.writerow(['entries','strategy','query','expected','rank_or_zero','shortlist'])
        for size in (62, 500, 1000, 5000):
            entries = list(catalog(size))
            contracts, providers = group(entries)
            assert sum(map(len, providers.values())) == size
            methods = {
                'flat': Index(entries),
                'grouped': Index(contracts.items()),
                'fusion': Hybrid(contracts.items()),
                'diversified': Diversified(contracts.items()),
            }
            for label, index in methods.items():
                top1 = top5 = count = 0
                elapsed = []
                for op, queries in CASES.items():
                    for q in queries:
                        for repeat in range(10):
                            start = time.perf_counter_ns()
                            hits = index.rank(q)
                            elapsed.append((time.perf_counter_ns()-start)/1e6)
                        names = [name for name,_ in hits]
                        position = names.index(op)+1 if op in names else 0
                        writer.writerow([size,label,q,op,position,'|'.join(names)])
                        count += 1
                        top1 += position == 1
                        top5 += position > 0
                print(size,label,top1,top5,count,round(statistics.quantiles(elapsed,n=100)[94],3))


if __name__ == '__main__':
    experiment()
