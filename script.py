import os
import sys

ENTRY_STRUC = '\n{2}<td><a class="opere-gallery" href="img/opere/wide/{0}" title="{1}"><img src="img/opere/wide/{0}" alt="{1}" width="150" height="200" class="border"></a></td>\n'

SEP_START = '{}<tr>'.format('\t' * 13)
SEP_END = '{}</tr>'.format('\t' * 13)

ITEMS_PER_ROW = 5

def _render(fname) -> str:
    name = os.path.splitext(fname)[0]
    return ENTRY_STRUC.format(fname, name, '\t' * 14)

def _gensep(c) -> str:
    if c != 0 and c % ITEMS_PER_ROW == 0:
        return f'\n{SEP_END}\n{SEP_START}\n'
    return ''

assert len(sys.argv) > 1, 'Not all arguments provided'

cnt = 0
res = ''
for _, _, filenames in os.walk(sys.argv[1]):
    for f in filenames:
        if f == '.DS_Store':
            continue
        res += _gensep(cnt)
        res += _render(f)
        cnt += 1

print(res)
