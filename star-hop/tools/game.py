#!/usr/bin/env python3
# 星星大冒險 的修改輔助工具（只用 Python 內建模組，說明見 ../AGENTS.md）
#   python3 tools/game.py check            檢查語法、被註解吃掉的程式、重複檔案是否一致
#   python3 tools/game.py slim             抽掉大段圖片與模型資料，產生好讀的 _slim/index.slim.html
#   python3 tools/game.py merge            把改好的 _slim/index.slim.html 和原本的資料合回 index.html
#   python3 tools/game.py sync             把 index.html 裡的劇情與音樂程式寫回 story.js、music.js
# 用 --html 路徑 可以指定別的遊戲檔（例如只下載了單一個 .html 的人）。
import argparse, hashlib, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = ('THREE', 'BG', 'PACK', 'ART')   # 不用讀的大段內容：程式庫和三行 base64 資料
OPTIONAL = ('THREE',)                   # 舊版遊戲檔從網路載入 Three.js，沒有這一段
COPIES = (('MUSIC', 'music/music.js', '/*/MUSIC*/'),
          ('STORY', 'blender/story.js', '/*ART*/const ART='))
# 看起來像程式、其實只是英文說明的註解（開頭幾個字）
HARMLESS = ('bright = title', 'O = sun block', 'springs and stomps set airDash')


def read(path):
    with open(path, encoding='utf-8', newline='') as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(text)


def data_line(name):
    if name == 'THREE':
        return re.compile(r'^<script>/\*THREE\*/$.*?^/\*/THREE\*/</script>$', re.M | re.S)
    return re.compile(r'^/\*%s\*/const \w+=.*$' % name, re.M)


def holder_line(name):
    return re.compile(r'^/\*@@DATA:%s:([0-9a-f]+)@@.*$' % name, re.M)


def strip_data(html):
    """回傳（把資料行換成空行的內容, {名稱: 原本那一行}）"""
    kept = {}
    for name in DATA:
        found = data_line(name).findall(html)
        if not found and name in OPTIONAL:
            continue
        if len(found) != 1:
            sys.exit('錯誤：資料段 %s 應該剛好一段，實際找到 %d 段' % (name, len(found)))
        kept[name] = found[0]
        html = data_line(name).sub('', html)
    return html, kept


def code_hash(html):
    return hashlib.sha1(strip_data(html)[0].encode()).hexdigest()[:12]


def script_of(html):
    a = html.index("<script>\n'use strict'") + len('<script>\n')
    return html[a:html.index('</script>', a)], html.count('\n', 0, a) + 1


def swallowed(js, base):
    """找出內容像程式的 // 註解（常見失誤：在一行中間插入註解，後半行就不執行了）"""
    i, n, stack, prev, out = 0, len(js), [], '', []
    while i < n:
        c = js[i]
        if c in '\'"':
            i += 1
            while i < n and js[i] != c:
                i += 2 if js[i] == '\\' else 1
            i += 1
            prev = c
            continue
        if c == '`' or (c == '}' and stack and stack[-1] == 0):
            if c == '}':
                stack.pop()
            i += 1
            while i < n:
                if js[i] == '\\':
                    i += 2
                    continue
                if js[i] == '`':
                    i += 1
                    break
                if js[i:i + 2] == '${':
                    stack.append(0)
                    i += 2
                    break
                i += 1
            prev = '`'
            continue
        if c == '{' and stack:
            stack[-1] += 1
        if c == '}' and stack:
            stack[-1] -= 1
        if js[i:i + 2] == '//':
            j = js.find('\n', i)
            j = n if j < 0 else j
            t = js[i + 2:j].strip()
            if re.search(r'[\w\)\]]\s*(\+|-)?=[^=]|\w\([^()]*\)\s*;|;\s*(if|const|let|break|return|G\.|p\.|e\.|\$\()|\.\w+\([^)]*\);|break;', t) \
                    and not t.startswith(HARMLESS):
                out.append((base + js.count('\n', 0, i), t))
            i = j
            continue
        if js[i:i + 2] == '/*':
            i = js.index('*/', i) + 2
            continue
        if c == '/' and (prev == '' or prev in '(,=:[!&|?{};\n'):
            i += 1
            in_class = False
            while i < n and (js[i] != '/' or in_class):
                if js[i] == '\\':
                    i += 1
                elif js[i] == '[':
                    in_class = True
                elif js[i] == ']':
                    in_class = False
                i += 1
            i += 1
            prev = '/'
            continue
        if not c.isspace():
            prev = c
        i += 1
    return out


def embedded(html, tag, end):
    mark = '/*%s*/\n' % tag
    a = html.index(mark) + len(mark)
    return html[a:html.index(end, a)]


def check(html_path):
    html = read(html_path)
    if holder_line('PACK').search(html):
        sys.exit('這是精簡版，請先 merge 再檢查')
    strip_data(html)
    print('✔ 大段資料都在')
    if re.search(r'<(script|link|img|audio)\b[^>]*\b(src|href)=["\']https?:', strip_data(html)[0]):
        bad_net = True
        print('✘ 有需要連網才能載入的內容，離線會玩不了')
    else:
        bad_net = False
    bad = int(bad_net)
    js, base = script_of(html)
    node = shutil.which('node')
    if node:
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'game.js')
            write(p, js)
            r = subprocess.run([node, '--check', p], capture_output=True, text=True)
        if r.returncode:
            bad += 1
            print('✘ 語法錯誤（game.js 第 N 行 = html 第 N+%d 行）\n%s' % (base - 1, r.stderr[:1500]))
        else:
            print('✔ JavaScript 語法正確')
    else:
        print('－ 沒有安裝 node，略過語法檢查')
    hits = swallowed(js, base)
    for line, text in hits:
        print('✘ 第 %d 行的註解看起來含有程式：%s' % (line, text[:160]))
    bad += bool(hits)
    if not hits:
        print('✔ 沒有發現被註解吃掉的程式')
    for tag, rel, end in COPIES:
        copy = os.path.join(ROOT, rel)
        if os.path.abspath(html_path) != os.path.join(ROOT, 'index.html') or not os.path.exists(copy):
            continue
        if embedded(html, tag, end) == read(copy):
            print('✔ %s 和 index.html 一致' % rel)
        else:
            bad += 1
            print('✘ %s 和 index.html 不一致（改在 index.html 就執行 sync；改在 %s 見 AGENTS.md）' % (rel, rel))
    sys.exit(1 if bad else 0)


def slim(html_path, slim_path):
    html = read(html_path)
    stamp = code_hash(html)
    for name in strip_data(html)[1]:
        note = '/*@@DATA:%s:%s@@ 大段資料已抽出。請原封不動保留這一行。*/' % (name, stamp)
        html = data_line(name).sub(lambda m: note, html)
    write(slim_path, html)
    print('已產生 %s（%d KB）' % (slim_path, len(html.encode()) // 1024))


def merge(html_path, slim_path, force):
    old = read(html_path)
    new = read(slim_path)
    _, kept = strip_data(old)
    for name in kept:
        found = holder_line(name).findall(new)
        if len(found) != 1:
            sys.exit('錯誤：精簡版裡的 %s 保留行應該剛好一行，實際 %d 行' % (name, len(found)))
        if found[0] != code_hash(old) and not force:
            sys.exit('錯誤：%s 在抽出精簡版之後又改過，合併會蓋掉那些修改。\n'
                     '請重新 slim；確定要蓋掉才加 --force。' % html_path)
        new = holder_line(name).sub(lambda m: kept[name], new)
    backup = os.path.join(os.path.dirname(os.path.abspath(slim_path)), 'before-merge.html')
    write(backup, old)
    write(html_path, new)
    print('已合併回 %s（合併前的版本存在 %s）' % (html_path, backup))


def sync(html_path):
    html = read(html_path)
    for tag, rel, end in COPIES:
        text = embedded(html, tag, end)
        path = os.path.join(ROOT, rel)
        if os.path.exists(path) and read(path) == text:
            print('－ %s 沒有變動' % rel)
        else:
            write(path, text)
            print('✔ 已更新 %s' % rel)


def main():
    ap = argparse.ArgumentParser(description='星星大冒險 修改輔助工具')
    ap.add_argument('command', choices=['check', 'slim', 'merge', 'sync'])
    ap.add_argument('--html', default=os.path.join(ROOT, 'index.html'))
    ap.add_argument('--slim', default=os.path.join(ROOT, '_slim', 'index.slim.html'))
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    if a.command == 'check':
        check(a.html)
    elif a.command == 'slim':
        slim(a.html, a.slim)
    elif a.command == 'merge':
        merge(a.html, a.slim, a.force)
    else:
        sync(a.html)


if __name__ == '__main__':
    main()
