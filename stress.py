"""Search distinct operation IDs under lexical interference."""
from benchmark import CASES
from retrieval import Hybrid, Diversified
from routing import Index, catalog
import csv
import random

DOMAINS = 'invoice dispute order sales payout contract customer account transfer portfolio webhook subscription capture'.split()
OBJECTS = 'history item note attachment tag policy threshold approval template reminder schedule exception alert archive forecast export recipient receipt audit fee balance hold statement region'.split()
VERBS = 'get list update create remove export verify lock unlock search cancel restore archive send review compare refund approve'.split()


def entries():
    extra = []
    for domain in DOMAINS:
        for obj in OBJECTS:
            for verb in VERBS:
                extra.append((f'{domain}_{obj}.{verb}', f'{verb} {domain} {obj}'))
    random.Random(73).shuffle(extra)
    return list(catalog()) + extra


if __name__ == '__main__':
    all_rows = entries()
    print('entries method top1 top5 queries')
    with open('stress.csv','w',newline='',encoding='utf8') as file:
        out = csv.writer(file)
        out.writerow(['size','method','query','target','rank_or_zero','shortlist'])
        for size in (62,500,1000,5000):
            for kind in (Index, Hybrid, Diversified):
                index = kind(all_rows[:size])
                assert len(index.cards) == size
                ranks = []
                for target, queries in CASES.items():
                    for q in queries:
                        names = [name for name,_ in index.rank(q)]
                        pos = names.index(target)+1 if target in names else 0
                        out.writerow([size,kind.__name__,q,target,pos,'|'.join(names)])
                        ranks.append(pos)
                print(size,kind.__name__,ranks.count(1),len(ranks)-ranks.count(0),len(ranks))
