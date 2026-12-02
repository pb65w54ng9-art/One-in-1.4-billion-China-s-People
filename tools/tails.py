import sys

path = sys.argv[1] if len(sys.argv) > 1 else 'source/original.html'
s = open(path, encoding='utf-8').read()
QUOTES = "\"'`"

for marker in ['const HISTORICAL_FAME_ORDER_ALL', 'const HISTORICAL_ROWS_ALL']:
    i = s.find(marker)
    j = s.index('=', i) + 1
    while s[j] in ' \n\r\t':
        j += 1
    depth = 0
    q = None
    end = None
    k = j
    while k < len(s):
        c = s[k]
        if q:
            if c == '\\':
                k += 2
                continue
            if c == q:
                q = None
            k += 1
            continue
        if c in QUOTES:
            q = c
            k += 1
            continue
        if c == '[':
            depth += 1
        elif c == ']':
            depth -= 1
            if depth == 0:
                end = k
                break
        k += 1
    print(marker, 'literal', j, '->', end)
    print('   tail:', repr(s[end:end + 60]))
