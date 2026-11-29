# Packs the story pictures into index.html as `const ART={...}` and inserts / refreshes the
# story-mode code from story.js. Pictures: art/story/*.png (drawn with the local ComfyUI),
# hero figures and faces: art/characters/*_portrait.webp (see char_portraits.py).
# run (in star-hop/): ComfyUI/.venv/bin/python blender/story_assets.py
import base64, io, re, glob, os
from PIL import Image
art = {}
def put(key, im, q):
    b = io.BytesIO(); im.save(b, 'WEBP', quality=q, method=6)
    art[key] = 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()
for f in sorted(glob.glob('art/story/*.png')):
    im = Image.open(f).convert('RGB'); put(os.path.basename(f)[:-4], im.resize((1120, 640), Image.LANCZOS), 72)
FACE = {'hoshi': (45, 5, 485, 445), 'luya': (80, 5, 460, 385), 'ahui': (100, 0, 440, 340)}
for n, box in FACE.items():
    p = Image.open(f'art/characters/{n}_portrait.webp').convert('RGBA')
    put('fig_' + n, p.resize((420, 540), Image.LANCZOS), 84)
    c = p.crop(box).resize((192, 192), Image.LANCZOS)
    bg = Image.new('RGBA', c.size, {'hoshi': (255, 226, 140, 255), 'luya': (196, 240, 170, 255), 'ahui': (255, 205, 160, 255)}[n])
    bg.alpha_composite(c); put('face_' + n, bg.convert('RGB'), 84)
html = open('index.html').read()
block = '/*ART*/const ART={' + ','.join(f"{k}:'{v}'" for k, v in art.items()) + '};/*/ART*/'
code = '/*STORY*/\n' + open('blender/story.js').read() + block + '\n/*/STORY*/\n'
if '/*STORY*/' in html: html = re.sub(r'/\*STORY\*/\n.*?/\*/STORY\*/\n', lambda m: code, html, flags=re.S)
else:
    mark = '// ================= main loop ================='
    assert mark in html
    html = html.replace(mark, code + '\n' + mark, 1)
open('index.html', 'w').write(html)
print({k: len(v) // 1024 for k, v in art.items()}, 'total KB', sum(map(len, art.values())) // 1024)
