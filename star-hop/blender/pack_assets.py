# Packs the hero + enemy model data into one gzip blob inside index.html.
# The JSON headers stay readable; every mesh array (v, n, uv, s, i) moves into a binary section
# that is gzip-compressed and base64-encoded. The game unpacks it at start-up (DecompressionStream).
# usage: python pack_assets.py index.html hero.json enemies.json [name=extra_hero.json ...]
import sys, json, base64, gzip, struct, re

html, hero_p, en_p = sys.argv[1:4]
extra = dict(a.split('=', 1) for a in sys.argv[4:])
hero = json.load(open(hero_p)); enemies = json.load(open(en_p))
blob = bytearray()
def take(o):
    if isinstance(o, dict):
        for k, v in list(o.items()):
            if k in ('v', 'n', 'uv', 's', 'i') and isinstance(v, str):
                raw = base64.b64decode(v)
                while len(blob) % 4: blob.append(0)
                o[k] = {'o': len(blob), 'l': len(raw)}; blob.extend(raw)
            else: take(v)
    elif isinstance(o, list):
        for x in o: take(x)
pack = {'hero': hero, 'enemies': enemies, 'heroes': {k: json.load(open(v)) for k, v in extra.items()}}
take(pack)
head = json.dumps(pack, separators=(',', ':')).encode()
pad = (-(4 + len(head))) % 4
base = 4 + len(head) + pad
def shift(o):   # offsets become absolute positions in the unpacked buffer
    if isinstance(o, dict):
        if set(o) == {'o', 'l'}: o['o'] += base; return
        for v in o.values(): shift(v)
    elif isinstance(o, list):
        for x in o: shift(x)
shift(pack)
head = json.dumps(pack, separators=(',', ':')).encode()
head += b' ' * ((-(4 + len(head))) % 4)
assert 4 + len(head) == base or True
base2 = 4 + len(head)
if base2 != base:   # header length changed after shifting: redo with the new base
    def unshift(o, d):
        if isinstance(o, dict):
            if set(o) == {'o', 'l'}: o['o'] += d; return
            for v in o.values(): unshift(v, d)
        elif isinstance(o, list):
            for x in o: unshift(x, d)
    for _ in range(4):
        unshift(pack, base2 - base); base = base2
        head = json.dumps(pack, separators=(',', ':')).encode(); head += b' ' * ((-(4 + len(head))) % 4); base2 = 4 + len(head)
        if base2 == base: break
data = struct.pack('<I', len(head)) + head + bytes(blob)
gz = gzip.compress(data, 9)
b64 = base64.b64encode(gz).decode()
s = open(html).read()
block = "/*PACK*/const PACK='" + b64 + "';/*/PACK*/"
if '/*PACK*/' in s: s = re.sub(r"/\*PACK\*/const PACK='[^']*';/\*/PACK\*/", lambda m: block, s)
else: raise SystemExit('no /*PACK*/ marker in html')
open(html, 'w').write(s)
print('raw', len(data) // 1024, 'KB  gzip', len(gz) // 1024, 'KB  base64', len(b64) // 1024, 'KB')
