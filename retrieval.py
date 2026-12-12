"""Two ranked lists, combined at operation level before binding a provider."""
import math
from collections import Counter, defaultdict
from routing import Index, words

# Each row defines a small domain context. Terms share dimensions when they
# occur in the same context. No remote model, downloads or fitted test labels.
CONTEXTS = """
invoice invoicing bill billing statement
send forward deliver issue email mail dispatch
subscription recurring renewal membership
cancel stop terminate withdraw void discontinue
sales revenue sell sold turnover income takings earnings
dispute disputes chargeback claim complaints cases contested
active open outstanding unresolved pending
list show enumerate display
get fetch retrieve lookup find inspect details
purchase order
refund return reverse reversal reimburse
charge capture settled
create new register add
webhook callback listener notification
help guide how explain instructions documentation policy manual
capabilities available supported tools operations functions
history logs request status previous last progress
update change modify edit
delete remove erase
balance funds wallet
transactions ledger activity
""".strip().splitlines()


def unit(counts):
    length = math.sqrt(sum(x*x for x in counts.values())) or 1
    return {key: value/length for key, value in counts.items()}


class Hybrid:
    def __init__(self, entries):
        self.lexical = Index(entries)
        self.cards = self.lexical.cards
        self.contexts = defaultdict(set)
        for num, row in enumerate(CONTEXTS):
            for term in words(row):
                self.contexts[term].add(num)
        self.postings = defaultdict(list)
        for name, card in self.cards.items():
            for dim, value in self.embed(card).items():
                self.postings[dim].append((name, value))

    def embed(self, text):
        result = Counter()
        for term in dict.fromkeys(words(text)):
            result.update(self.contexts.get(term, ()))
        return unit(result)

    def semantic(self, query, limit=20):
        scores = Counter()
        for dim, weight in self.embed(query).items():
            for name, value in self.postings[dim]:
                scores[name] += weight * value
        return scores.most_common(limit)

    def rank(self, query, k=5):
        scores = Counter()
        for hits in (self.lexical.rank(query, 20), self.semantic(query)):
            for rank, (name, _) in enumerate(hits, 1):
                scores[name] += 1 / (10 + rank)
        return scores.most_common(k)


def group(entries):
    """Collapse equivalent contracts only. Real connectors need reviewed mappings."""
    providers = defaultdict(list)
    cards = {}
    for name, card in entries:
        op = '.'.join(name.split('.')[-2:])
        providers[op].append(name)
        cards.setdefault(op, card)
    return cards, providers


def bind(providers, operation, service=None):
    """Resolve one authorized provider, with no arbitrary tie breaking."""
    choices = providers.get(operation, [])
    if service:
        choices = [name for name in choices if
                   (name.split('.')[0] if name.count('.') == 2 else 'demo') == service]
    return choices[0] if len(choices) == 1 else None


class Diversified(Hybrid):
    """Reserve seats for concise operation names and full descriptions."""
    def __init__(self, entries):
        super().__init__(entries)
        self.names = Index((name, name.replace('.', ' ').replace('_', ' ')) for name in self.cards)

    def rank(self, query, k=5):
        lists = [self.lexical.rank(query, k), self.names.rank(query, k), super().rank(query, k)]
        merged = {}
        for rank in range(k):
            for hits in lists:
                if rank < len(hits):
                    name, score = hits[rank]
                    merged.setdefault(name, 1 / (len(merged) + 1))
                    if len(merged) == k:
                        return list(merged.items())
        return list(merged.items())
