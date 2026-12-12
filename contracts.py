"""Validate supported arguments independently of any model response."""
import re
from datetime import timedelta

LABEL = r'[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?'
EMAIL = rf'[a-zA-Z0-9_%+-]+(?:\.[a-zA-Z0-9_%+-]+)*@(?:{LABEL}\.)+[a-zA-Z]{{2,63}}'
MONEY = r'(?:\$|USD ?)\d{1,7}(?:\.\d{1,2})?'
DRAFT = re.compile(
    rf'(?:(?:could|can|would) you )?(?:please )?(?:send|email|issue|deliver|mail) '
    rf'(?:an? )?(?:(?:invoice|bill) (?:for |of )?({MONEY})|({MONEY}) (?:invoice|bill))'
    rf'(?: to(?: ({EMAIL}))?)?[.?]?', re.I | re.ASCII)


def report(today, q):
    if not re.search(r'\b(last|previous|prior) (calendar )?month\b', q):
        return 'clarify', 'Only the previous calendar month is available.'
    if re.search(r'\b(fees?|tax|profit|compare|versus|today|yesterday|week|year|excluding|except)\b', q):
        return 'clarify', 'Choose gross sales or sales after refunds for last month.'
    terms = set(re.findall(r'[a-z]+', q))
    allowed = set(('what were was are is the my our total amount of sales sale volume for last '
                   'calendar previous prior month how much did we i sell sold earn make revenue '
                   'turnover gross net after before refunds refund show me in give please can you '
                   'tell report on get calculate takings income and both usd dollars eur euros dollar euro').split())
    if terms - allowed or re.search(r'[^a-z ?.,!$€]', q):
        return 'clarify', 'Supported filters are USD or EUR and gross or net sales last month.'
    euro = bool(terms & {'eur','euro','euros'}) or '€' in q
    dollar = bool(terms & {'usd','dollar','dollars'}) or '$' in q
    if euro and dollar:
        return 'clarify', 'Choose one currency. No FX conversion is available.'
    currency = 'EUR' if euro else 'USD'
    end = today.replace(day=1)
    start = (end - timedelta(days=1)).replace(day=1)
    rows = [(start,'sale','USD',12500), (start,'sale','USD',5000),
            (start,'refund','USD',1000), (end,'sale','USD',700),
            (start,'sale','EUR',9500), (start,'refund','EUR',500)]
    totals = {'sale':0,'refund':0}
    for day, kind, code, cents in rows:
        if start <= day < end and code == currency:
            totals[kind] += cents
    gross = totals['sale']
    net = gross - totals['refund']
    fields = []
    if 'gross' in terms or not terms & {'net','after'}:
        fields.append(f'gross completed sales = {currency} {gross/100:,.2f}')
    if terms & {'net','after'}:
        fields.append(f'net sales after refunds = {currency} {net/100:,.2f}')
    return 'ok', f'{start:%B %Y} ' + ', '.join(fields) + ' (fixture)'
