#!/usr/bin/env python3
"""把页面草稿拼成单个离线 HTML。

用法：python3 <skill>/scripts/inline.py page.html [-o 成品.html]

草稿里写标记，脚本替换成文件全文，模型不用把这些文件读进上下文：
  /*@inline base.css*/、/*@inline canvas.js*/、/*@inline components.js*/、<!--@inline icons.svg-->
  /*@inline instruments/optics.js*/、/*@inline vendor/three.min.js*/   路径相对 references/assets/
  拼第一个器材文件时自动带上 instruments/art.js（器材的美术外形和 art()），只留页面用得到的外形
  文件第一行写 // @requires 的，先拼它列出的文件
  页面调用了哪个文件里的函数（axes、beaker、THREE.…），没写标记时自动补上这个文件，补了哪些写在报告里
  @image:scene.jpg                                                    图片路径相对草稿所在目录，换成 data URL
  /*@hanzi:潭鱼*/       换成这几个字的笔顺数据 {"潭": {...}, "鱼": {...}}，配 /*@inline vendor/hanzi-writer.min.js*/ 用
图片长边超过 1600 px 或大于 300 KB 时先压缩（有 Pillow 用 Pillow，macOS 用 sips）。
检测到已知境外来源底图、外部链接或页面网址时停止打包。成功时报告页面大小和图片数。
"""
import base64
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
from html.parser import HTMLParser

ASSETS = os.path.realpath(os.path.join(os.path.dirname(__file__), '..', 'references', 'assets'))
INLINE = re.compile(r'(?:/\*|<!--)\s*@inline\s+([\w./-]+)\s*(?:\*/|-->)')
IMAGE = re.compile(r'@image:([^"\'\s)>]+)')
HANZI = re.compile(r'/\*\s*@hanzi:([^\s*]+)\s*\*/')
MIME = {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.gif': 'image/gif', '.svg': 'image/svg+xml'}
MAX_SIDE, MAX_BYTES = 1600, 300 * 1024


INCLUDED = set()
REQUIRES = re.compile(r'^//\s*@requires\s+(.+)$')
FOREIGN_MAPS = {'vendor/land-110m.js', 'vendor/land-islands.js', 'vendor/land-detail.js'}
FOREIGN_MAP_DECLARATION = re.compile(r'^\s*var LAND_(?:110M|ISLANDS|DETAIL)\s*=\s*\{', re.M)
EXTERNAL_URL = re.compile(r'(?:[a-z][a-z0-9+.-]*:)?//', re.I)
VISIBLE_URL = re.compile(
    r'(?:https?://|www\.)[^\s<>"\u3000-\u303f]+|'
    r'(?<![\w@.-])(?:[a-z0-9-]+\.)+(?:com|cn|org|net|edu|gov|io|app|link|invalid)(?![\w.-])',
    re.I | re.ASCII,
)
CSS_EXTERNAL_URL = re.compile(
    r'''(?:\burl\(\s*['"]?|\B@import\s+['"])(?:(?:[a-z][a-z0-9+.-]*:)?//)''',
    re.I,
)
RESOURCE_ATTRIBUTES = {'href', 'xlink:href', 'src', 'poster', 'action', 'formaction',
                       'data', 'cite', 'background', 'longdesc', 'manifest'}
TEXT_ATTRIBUTES = {'title', 'alt', 'placeholder', 'aria-label', 'aria-description'}


class OfflineCheck(HTMLParser):
    """对拼接后的 HTML 做一次静态检查，脚本中的命名空间和库注释不算页面内容。"""

    section = None

    def fail(self, message):
        line, column = self.getpos()
        sys.exit(f'离线检查失败（第 {line} 行，第 {column + 1} 列）：{message}')

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if not value:
                continue
            value = value.strip()
            if name in RESOURCE_ATTRIBUTES and (name != 'data' or tag == 'object'):
                embedded = value.lower().startswith('data:') and tag not in {'a', 'area', 'script'}
                if not (value.startswith('#') or embedded):
                    self.fail(f'<{tag}> 的 {name} 引用了组件以外的地址')
            if name in {'srcset', 'imagesrcset', 'ping'} and EXTERNAL_URL.search(value):
                self.fail(f'<{tag}> 的 {name} 包含外部地址')
            if name in TEXT_ATTRIBUTES and VISIBLE_URL.search(value):
                self.fail(f'<{tag}> 的 {name} 包含网址')
            if name == 'style' and CSS_EXTERNAL_URL.search(value):
                self.fail(f'<{tag}> 的样式引用了外部资源')
        if tag in ('script', 'style'):
            self.section = tag
        if tag == 'meta':
            attrs = dict(attrs)
            if (attrs.get('http-equiv') or '').strip().lower() == 'refresh':
                self.fail('自动跳转会离开互动组件')

    def handle_endtag(self, tag):
        if tag == self.section:
            self.section = None

    def handle_data(self, data):
        if self.section == 'script':
            if FOREIGN_MAP_DECLARATION.search(data):
                self.fail('找到了 Natural Earth 海陆数据，请换用 SVG 经纬网或合规离线底图')
        elif self.section == 'style':
            if CSS_EXTERNAL_URL.search(data):
                self.fail('样式引用了外部资源')
        elif VISIBLE_URL.search(data):
            self.fail('页面文字包含网址')


def requires(path):
    """文件第一行 `// @requires a.js b.js` 列出的依赖（相对 references/assets/）。"""
    with open(path, encoding='utf-8') as f:
        m = REQUIRES.match(f.readline())
    return m.group(1).split() if m else []


def asset(name, parents=()):
    path = os.path.realpath(os.path.join(ASSETS, name))
    if os.path.commonpath((ASSETS, path)) != ASSETS or not os.path.isfile(path):
        sys.exit(f'找不到素材 {name}（相对 references/assets/）')
    name = os.path.relpath(path, ASSETS).replace(os.sep, '/')
    chain = (*parents, name)
    if name in FOREIGN_MAPS or name.startswith('basemaps/'):
        sys.exit(f'禁止打包境外来源底图（{" → ".join(chain)}）。请用 SVG 经纬网或合规离线底图。')
    if name.endswith('.js') and name in INCLUDED:  # 已经作为别的文件的依赖或标记拼过（geometry.js 带上的 math.js，ocean.js 带上的 geo.js、atmos.js），跳过
        return ''
    deps = requires(path)
    # 器材文件依赖 art.js（美术外形），第一次拼器材文件时自动带上；第一行写了 @requires 的（geo.js）改拼它列出的库和数据
    if not deps and name.startswith('instruments/') and not name.startswith('instruments/art') and 'art' not in INCLUDED:
        INCLUDED.add('art')
        return ART_SLOT + '\n;\n' + asset(name)
    pre = ''.join(asset(d, chain) + '\n;\n' for d in deps if d not in INCLUDED)
    text = pre + open(path, encoding='utf-8').read()
    if name.endswith('.js'):
        INCLUDED.add(name)
    if name.endswith('.svg'):  # 去掉文件头注释，只留 <svg>
        text = re.sub(r'^\s*<!--.*?-->\s*', '', text, flags=re.S)
    return text.replace('</script', '<\\/script')


# 自动补标记：库文件按这个顺序拼。函数和顶层变量从文件里读，离线库按页面里出现的名字认
CORE = ['canvas.js', 'components.js']
VENDOR = [('vendor/three.min.js', re.compile(r'\bTHREE\.')), ('vendor/p5.min.js', re.compile(r'\bnew\s+p5\s*\(|\bp5\.')),
          ('vendor/hanzi-writer.min.js', re.compile(r'\bHanziWriter\b'))]
DEFINES = re.compile(r'^(?:function\s+(\w+)\s*\(|var\s+([A-Z][A-Z0-9_]+)\b)', re.M)


def library():
    """[(文件, 它定义的名字)]：canvas.js、components.js 和 instruments/ 下除 art.js 外的器材文件。"""
    files = CORE + sorted('instruments/' + f for f in os.listdir(os.path.join(ASSETS, 'instruments')) if f.endswith('.js') and not f.startswith('art'))
    out = []
    for f in files:
        text = open(os.path.join(ASSETS, f), encoding='utf-8').read()
        out.append((f, {a or b for a, b in DEFINES.findall(text)}, text))
    return out


OWN = re.compile(r'\bfunction\s+(\w+)\s*\(|\b(?:var|let|const)\s+(\w+)\s*=')


def uses(text, names):
    """text 调用了 names 里的哪个名字：函数要写成调用 name(，大写的顶层变量出现即算。注释不算；text 自己定义的名字（内层函数、同名变量）不算。"""
    code = re.sub(r"/\*[\s\S]*?\*/|(?<!:)//[^\n]*", "", text)
    names = names - {a or b for a, b in OWN.findall(code)}
    return next((n for n in names if re.search(r'(?<![\w.$])' + re.escape(n) + (r'(?![\w$])' if n.isupper() else r'\s*\('), code)), None)


def missing_assets(html):
    """页面用到、草稿里又没写标记的库文件，含它们之间的依赖，按拼接顺序排。"""
    written = set(INLINE.findall(html))
    page = INLINE.sub('', html)
    lib = library()
    need, todo = set(), [page]
    while todo:
        text = todo.pop()
        for f, names, src in lib:
            if f not in need and uses(text, names):
                need.add(f)
                todo.append(src)
    order = [f for f, _, _ in lib if f in need]
    vend = [f for f, pat in VENDOR if pat.search(page)]
    return [f for f in vend + order if f not in written]


def add_markers(html, files):
    """把缺的标记写成 <script>，放在第一段页面自己的脚本前面。"""
    tags = ''.join(f'<script>/*@inline {f}*/</script>\n' for f in files)
    for m in re.finditer(r'<script\b[^>]*>([\s\S]*?)</script>', html):
        if not INLINE.fullmatch(m.group(1).strip()):
            return html[:m.start()] + tags + html[m.start():]
    return html.replace('</body>', tags + '</body>') if '</body>' in html else html + tags


ART_SLOT = '/*@art-slot*/'
NAME = re.compile(r'[\'"]([a-z][a-z0-9-]*)[\'"]')


def art_for(html):
    """只留页面里用得到的美术外形：器材代码和页面里出现过的外形名，或以「名字-」开头拼出的名字（'microscope-mirror-' + …）。"""
    import json
    text = open(os.path.join(ASSETS, 'instruments', 'art.js'), encoding='utf-8').read().replace('</script', '<\\/script')
    head, rest = text.split('var ART = ', 1)
    data, tail = rest.split(';\nvar ART_DEFS', 1)
    arts = json.loads(data)
    used = set(NAME.findall(html))
    prefixes = [u for u in used if u.endswith('-')]
    keep = {k: v for k, v in arts.items() if k in used or any(k.startswith(p) for p in prefixes)}
    return head + 'var ART = ' + json.dumps(keep, ensure_ascii=False, separators=(',', ':')) + ';\nvar ART_DEFS' + tail


def compress(path):
    """返回 (bytes, mime)。照片压成长边 ≤1600 的 JPEG，透明 PNG 保持 PNG。"""
    ext = os.path.splitext(path)[1].lower()
    data = open(path, 'rb').read()
    if ext == '.svg':
        return data, MIME[ext]
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(data))
        if max(im.size) <= MAX_SIDE and len(data) <= MAX_BYTES:
            return data, MIME.get(ext, 'image/png')
        im.thumbnail((MAX_SIDE, MAX_SIDE))
        out = io.BytesIO()
        if im.mode in ('RGBA', 'LA') or (im.mode == 'P' and 'transparency' in im.info):
            im.save(out, 'PNG', optimize=True)
            return out.getvalue(), 'image/png'
        im.convert('RGB').save(out, 'JPEG', quality=80)
        return out.getvalue(), 'image/jpeg'
    except ImportError:
        pass
    if len(data) > MAX_BYTES and shutil.which('sips'):
        tmp = tempfile.mktemp(suffix='.jpg')
        subprocess.run(['sips', '-Z', str(MAX_SIDE), '-s', 'format', 'jpeg', '-s', 'formatOptions', '80', path, '--out', tmp], capture_output=True)
        if os.path.isfile(tmp):
            return open(tmp, 'rb').read(), 'image/jpeg'
    return data, MIME.get(ext, 'image/png')


def hanzi(chars):
    """Hanzi Writer 笔顺数据：vendor/hanzi-writer-data.txt.xz 每行「字<TAB>原 JSON」，只取用到的字。"""
    import lzma
    want, found = list(dict.fromkeys(chars)), {}
    with lzma.open(os.path.join(ASSETS, 'vendor', 'hanzi-writer-data.txt.xz'), 'rt', encoding='utf-8') as f:
        for line in f:
            c, _, data = line.rstrip('\n').partition('\t')
            if c in want:
                found[c] = data
                if len(found) == len(want):
                    break
    missing = [c for c in want if c not in found]
    if missing:
        sys.exit('Hanzi Writer 数据里没有这些字：' + ''.join(missing))
    return '{' + ','.join(f'"{c}":{found[c]}' for c in want) + '}'


def main():
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        print(__doc__)
        sys.exit(0 if args else 2)
    src = args[0]
    out = args[args.index('-o') + 1] if '-o' in args else src
    base = os.path.dirname(os.path.abspath(src))
    html = open(src, encoding='utf-8').read()

    added = missing_assets(html)
    if added:
        html = add_markers(html, added)
    html = INLINE.sub(lambda m: asset(m.group(1)), html)
    if ART_SLOT in html:
        html = html.replace(ART_SLOT, art_for(html), 1)
    if HANZI.search(html):   # 笔顺数据按 Arphic Public License 分发，许可文本随成品一起走
        html = HANZI.sub(lambda m: hanzi(m.group(1)), html)
        apl = open(os.path.join(ASSETS, 'vendor', 'hanzi-writer-data.ARPHICPL.TXT'), encoding='utf-8').read().replace('--', '- -')
        note = '<!-- Hanzi Writer stroke data: Make Me a Hanzi, (c) 1999 Arphic Technology Co., Ltd., (c) 2016 Shaunak Kishore; Arphic Public License.\n' + apl + '\n-->\n'
        html = html.replace('</html>', note + '</html>') if '</html>' in html else html + note

    images, total = [], 0
    def embed(m):
        nonlocal total
        path = os.path.join(base, m.group(1))
        if not os.path.isfile(path):
            sys.exit(f'找不到图片 {m.group(1)}（相对 {base}）')
        data, mime = compress(path)
        images.append((m.group(1), len(data)))
        total += len(data)
        return f'data:{mime};base64,' + base64.b64encode(data).decode()
    html = IMAGE.sub(embed, html)

    left = INLINE.findall(html) + IMAGE.findall(html) + HANZI.findall(html)
    if left:
        sys.exit('残留标记：' + '，'.join(left))
    check = OfflineCheck()
    check.feed(html)
    check.close()
    open(out, 'w', encoding='utf-8').write(html)

    print(f'{out}：{len(html.encode()) // 1024} KB，图片 {len(images)} 张，合计 {total // 1024} KB')
    if added:
        print('自动补上：' + '，'.join(added))
    for name, size in images:
        print(f'  {name} {size // 1024} KB' + ('（超过 300 KB）' if size > MAX_BYTES else ''))
    if total > 2 * 1024 * 1024:
        print('图片合计超过 2 MB，减少张数或尺寸')


if __name__ == '__main__':
    main()
