"""Inspect Postman v2-style nested items offline. Never execute scripts or copy secrets."""
import json
import re
import sys


def inspect(items, path=()):
    for pos, item in enumerate(items):
        key = path + (str(pos),)
        if 'item' in item:
            yield from inspect(item['item'], key)
            continue
        request = item.get('request')
        if not isinstance(request, dict):
            raise ValueError('Expected structured request')
        method = request.get('method', '').upper()
        if method not in {'GET','POST','PATCH','DELETE','PUT'}:
            raise ValueError('Review unsupported verb')
        label = item.get('name','')
        if not re.fullmatch(r'[a-zA-Z0-9 _.-]{1,100}', label):
            raise ValueError('Review request name')
        yield {'source_position': '.'.join(key), 'label': label,
               'verb': method, 'enabled': False}


if __name__ == '__main__':
    with open(sys.argv[1], encoding='utf-8-sig') as src:
        print(json.dumps(list(inspect(json.load(src)['item'])), indent=2))
