#!/usr/bin/env python3
"""课件配图：一次检索并拼成一张总览图，选定后只下载选中的大图。

检索（一条命令处理全部概念）：
  python3 images.py search <目录前缀> "<概念>|<关键词1>,<关键词2>[|<来源>]" ...
  目录前缀推荐 auto（系统临时目录，Windows/Mac 均可）；每次新建唯一目录并打印，下载时用它。
  来源可选（多个用逗号分隔，按顺序检索，凑够每个概念的候选数为止）：
    commons  维基共享资源（默认），不足时依次用 wiki、必应、搜狗补足
    bing     必应中国图片公开搜索页（国内可访问）
    sogou    搜狗图片公开搜索页（国内可访问；缩略图在腾讯 CDN，够大时下载优先用它）
    wiki     中英文维基百科条目的配图（地名、建筑、文物、人物等，关键词含中文时查中文维基）
    cma      克利夫兰艺术博物馆（文物与艺术品，含中国、日本藏品，棚拍画质高）
    met      大都会博物馆（文物与艺术品；部分网络已停用，失败时自动换 cma）
    nasa     NASA 影像库（天文、地球、航天）
  指定的来源不可用或候选不足时，自动用备用来源补足（commons→wiki，cma/met→另一家→commons，
  nasa→commons，wiki→commons）；Commons 搜索接口失败时，改用 api.wikimedia.org 搜索并经维基百科接口取图片信息。
  国外来源共用检索开始后的 10 秒，连不上或超时就转国内；必应、搜狗总是排在最后兜底，无外网也能出图。
  关键词中英文都写：国外来源按所写顺序检索，必应/搜狗中文词优先。公开页面可能改版，403/429或连续两次无可解析结果后停止该源。
  输出 <该目录>/overview.jpg（每行一个概念，格子编号如 A1、B3）与 candidates.json。

下载选中的图：
  python3 images.py fetch <工作目录> <输出目录> A3=jianmen C1=dna@1920 ...
  默认取 1280px 宽；名称后加 @1920 取更大的图（首屏背景）。保存为 <输出目录>/<名称>.jpg。
  维基图片依次尝试 thumb.wikimedia.org 标准尺寸、Special:FilePath 指定宽度、较小一档尺寸，
  不访问 upload.wikimedia.org 原图（常被 403／429 拒绝）。

只用 curl 访问网络；检索并发 3，缩略图并发 6，同域最多 2 个在途请求。
首次连接某域名最多等 8 秒，成功后降到 4 秒；连续 2 次连不上才熔断，因总预算不够而中断的不算。
商业图库（alamy、摄图网等）的结果排到最后，只降权不删除；403/410 不重试，429 按 Retry-After 暂停该域名，先走其他来源。
搜索含缩略图共用 30 秒网络预算，下载批次共用 45 秒；达到预算停止新请求、保留已有结果。
不强制前置探测，不因 Commons 主通道失败禁用 REST 通道，不把空结果或 JSON 错误当断网。
python3 images.py probe 可选诊断 API；--doctor 仅查 curl/Pillow，不联网。
缺 Pillow 时检索保留缩略图与 candidates.json；fetch 跳过，避免假 JPEG 或未验证图片。无可用结果退出 3。
"""
import json
import html
from html.parser import HTMLParser
import tempfile
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

UA = 'edu-html/1.0 (classroom courseware)'
SEARCH_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
SEARCH_HOSTS = {'cn.bing.com', 'www.bing.com', 'pic.sogou.com'}
SEARCH_FAILURES = {}
PER_CONCEPT = 5
MIN_WIDTH = 800
MAX_RATIO = 3.0
STEPS = (500, 960, 1280, 1920)
CELL_W, CELL_H, LABEL_H = 300, 200, 22
CONNECT_TIMEOUT = 4
COLD_CONNECT_TIMEOUT = 8
FAIL_LIMIT = 2
SEARCH_BUDGET = 30
FOREIGN_BUDGET = 10
DOMESTIC = ('bing', 'sogou')
FETCH_BUDGET = 45
PROBE_URLS = {
    'bing': 'https://cn.bing.com/images/search?q=crystal&form=HDRSC2',
    'sogou': 'https://pic.sogou.com/pics?query=crystal',
    'commons': 'https://commons.wikimedia.org/w/api.php?action=query&format=json&titles=Main%20Page',
    'commons-rest': 'https://api.wikimedia.org/core/v1/commons/search/page?q=Earth&limit=1',
    'wiki-en': 'https://en.wikipedia.org/w/api.php?action=query&format=json&titles=Earth',
    'wiki-zh': 'https://zh.wikipedia.org/w/api.php?action=query&format=json&titles=地球',
    'cma': 'https://openaccess-api.clevelandart.org/api/artworks/?limit=1',
    'met': 'https://collectionapi.metmuseum.org/public/collection/v1/departments',
    'nasa': 'https://images-api.nasa.gov/search?q=earth&page_size=1',
}
HEALTH = {}
FAIL_STREAK = {}
DEAD = set()
WARM = set()
STOCK_HOSTS = ('alamy.', 'gettyimages.', 'shutterstock.', 'istockphoto.', 'dreamstime.', '123rf.',
               'depositphotos.', 'worthpoint.', 'vcg.com', '699pic.', 'nipic.', '58pic.', 'ibaotu.',
               'quanjing.', 'huitu.', 'redocn.')
COOLDOWN = {}
GATES = {}
LOCK = threading.Lock()
DEADLINE = float('inf')
API_DEADLINE = float('inf')
FOREIGN_DEADLINE = float('inf')


def begin_network(seconds):
    global DEADLINE, API_DEADLINE, FOREIGN_DEADLINE
    with LOCK:
        HEALTH.clear()
        FAIL_STREAK.clear()
        DEAD.clear()
        WARM.clear()
        COOLDOWN.clear()
        GATES.clear()
        SEARCH_FAILURES.clear()
        DEADLINE = time.monotonic() + seconds
        API_DEADLINE = FOREIGN_DEADLINE = DEADLINE


def curl(url, timeout=8, binary=False, deadline=None, redirects=0):
    """逐跳按实际域名准入；所有跳转共用单次时限与批次预算。"""
    outer = min(DEADLINE, deadline if deadline is not None else DEADLINE)
    deadline = min(outer, time.monotonic() + timeout)
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ('http', 'https') or redirects > 5:
        return 0, None
    host = parts.netloc.lower()
    with LOCK:
        gate = GATES.setdefault(host, threading.BoundedSemaphore(2))
    if not gate.acquire(timeout=max(0, deadline - time.monotonic())):
        return 0, None
    try:
        with LOCK:
            left = deadline - time.monotonic()
            if left <= 0 or host in DEAD:
                return 0, None
            if COOLDOWN.get(host, 0) > time.monotonic():
                return 429, None
            connect = CONNECT_TIMEOUT if host in WARM else COLD_CONNECT_TIMEOUT
            cut_short = outer - time.monotonic() < connect
        try:
            result = subprocess.run(
                ['curl', '-s', '--connect-timeout', str(min(connect, left)),
                 '--max-time', str(left), '-A', SEARCH_UA if host in SEARCH_HOSTS else UA,
                 '-D', '-', '-w', '\n%{http_code}', url],
                capture_output=True, timeout=left + 0.5)
            body, _, code = result.stdout.rpartition(b'\n')
            status = int(code) if code.strip().isdigit() and result.returncode == 0 else 0
        except (OSError, subprocess.TimeoutExpired):
            body, status = b'', 0
        head, sep, content = body.partition(b'\r\n\r\n')
        while sep and content.startswith(b'HTTP/'):
            head, sep, content = content.partition(b'\r\n\r\n')
        with LOCK:
            HEALTH[host] = status
            if status:
                WARM.add(host)
                FAIL_STREAK[host] = 0
            elif not cut_short:
                FAIL_STREAK[host] = FAIL_STREAK.get(host, 0) + 1
            if FAIL_STREAK.get(host, 0) >= FAIL_LIMIT:
                DEAD.add(host)
            if status == 429:
                match = re.search(rb'(?im)^retry-after:\s*(\d+)', head)
                COOLDOWN[host] = time.monotonic() + (int(match.group(1)) if match else 60)
        if status == 200:
            return status, content if binary else content.decode('utf-8', 'replace')
    finally:
        gate.release()
    if status in (301, 302, 303, 307, 308):
        location = re.search(rb'(?im)^location:\s*([^\r\n]+)', head)
        if location:
            target = urllib.parse.urljoin(url, location.group(1).decode('utf-8', 'replace').strip())
            return curl(target, timeout, binary, deadline, redirects + 1)
    return status, None


def get_json(url, source=None):
    status, text = curl(url, deadline=min(API_DEADLINE, FOREIGN_DEADLINE))
    if status == 200 and text:
        try:
            data = json.loads(text)
            return data if isinstance(data, dict) else None
        except ValueError:
            pass
    return None


def usable(width, height):
    return width >= MIN_WIDTH and height and max(width / height, height / width) <= MAX_RATIO


def commons_item(title, info):
    thumb, width, height = info.get('thumburl', ''), info.get('width', 0), info.get('height', 1)
    if info.get('mime') not in ('image/jpeg', 'image/png', 'image/webp'):
        return None
    if 'thumb.wikimedia.org' not in thumb or '/330px-' not in thumb or not usable(width, height):
        return None
    return {'source': 'commons', 'title': title.removeprefix('File:'), 'width': width, 'height': height,
            'thumb': thumb.split('?')[0]}


def search_commons(keyword):
    query = urllib.parse.urlencode({
        'action': 'query', 'format': 'json', 'generator': 'search', 'gsrnamespace': 6,
        'gsrsearch': f'{keyword} filetype:bitmap', 'gsrlimit': 15,
        'prop': 'imageinfo', 'iiprop': 'url|size|mime', 'iiurlwidth': 330})
    data = get_json('https://commons.wikimedia.org/w/api.php?' + query, 'commons')
    if data is None:
        return search_commons_rest(keyword)
    pages = sorted(data.get('query', {}).get('pages', {}).values(), key=lambda p: p.get('index', 0))
    found = [commons_item(page['title'], (page.get('imageinfo') or [{}])[0]) for page in pages]
    return [item for item in found if item]


def search_commons_rest(keyword):
    """Commons 搜索接口不可用时：api.wikimedia.org 搜索文件名，再经维基百科接口取尺寸与缩略图。"""
    query = urllib.parse.urlencode({'q': keyword, 'limit': 15})
    data = get_json('https://api.wikimedia.org/core/v1/commons/search/page?' + query, 'commons-rest') or {}
    titles = [page['key'] for page in data.get('pages', []) if page.get('key', '').startswith('File:')]
    titles = [title for title in titles if re.search(r'\.(jpe?g|png|webp)$', title, re.I)]
    if not titles:
        return []
    query = urllib.parse.urlencode({'action': 'query', 'format': 'json', 'titles': '|'.join(titles[:15]),
                                    'prop': 'imageinfo', 'iiprop': 'url|size|mime', 'iiurlwidth': 330})
    info = get_json('https://en.wikipedia.org/w/api.php?' + query, 'commons-rest') or {}
    pages = {page['title']: page for page in info.get('query', {}).get('pages', {}).values()}
    normalized = {n['from']: n['to'] for n in info.get('query', {}).get('normalized', [])}
    found = []
    for title in titles:
        page = pages.get(normalized.get(title, title))
        if page:
            item = commons_item(page['title'], (page.get('imageinfo') or [{}])[0])
            if item:
                found.append(item)
    return found


def search_wiki(keyword):
    """维基百科条目配图：关键词含中文时查中文维基，否则查英文维基。"""
    host = 'zh.wikipedia.org' if re.search(r'[\u4e00-\u9fff]', keyword) else 'en.wikipedia.org'
    query = urllib.parse.urlencode({'action': 'query', 'format': 'json', 'generator': 'search', 'gsrsearch': keyword,
                                    'gsrlimit': 10, 'prop': 'pageimages', 'piprop': 'thumbnail|original|name',
                                    'pithumbsize': 330})
    data = get_json(f'https://{host}/w/api.php?' + query, 'wiki') or {}
    pages = sorted(data.get('query', {}).get('pages', {}).values(), key=lambda p: p.get('index', 0))
    found = []
    for page in pages:
        thumb = (page.get('thumbnail') or {}).get('source', '').split('?')[0]
        original = page.get('original') or {}
        width, height = original.get('width', 0), original.get('height', 1)
        if '/330px-' not in thumb or not re.search(r'\.(jpe?g|png|webp)$', page.get('pageimage', ''), re.I):
            continue
        if not usable(width, height):
            continue
        found.append({'source': 'wiki', 'title': page.get('title', '')[:80], 'width': width, 'height': height,
                      'thumb': thumb})
    return found


def search_nasa(keyword):
    query = urllib.parse.urlencode({'q': keyword, 'media_type': 'image', 'page_size': 15})
    data = get_json('https://images-api.nasa.gov/search?' + query, 'nasa') or {}
    found = []
    for item in data.get('collection', {}).get('items', []):
        links = {link.get('href', '').rsplit('~', 1)[-1].split('.')[0]: link for link in item.get('links', [])}
        if 'thumb' not in links:
            continue
        best = links.get('large') or links.get('medium') or links['thumb']
        width, height = best.get('width', 0), best.get('height', 1)
        if width and max(width / height, height / width) > MAX_RATIO:
            continue
        title = (item.get('data') or [{}])[0].get('title', '')
        found.append({'source': 'nasa', 'title': title[:80], 'width': width, 'height': height,
                      'thumb': links['thumb']['href'],
                      'sizes': {key: links[key]['href'] for key in ('medium', 'large') if key in links}})
    return found


def search_cma(keyword):
    """克利夫兰艺术博物馆开放资料（CC0）：web 图约 900px 作缩略图，print 图约 3400px 下载后缩小。"""
    query = urllib.parse.urlencode({'q': keyword, 'has_image': 1, 'cc0': 1, 'limit': 12})
    data = get_json('https://openaccess-api.clevelandart.org/api/artworks/?' + query, 'cma') or {}
    found = []
    for art in data.get('data', []):
        images = art.get('images') or {}
        web, large = images.get('web') or {}, images.get('print') or images.get('web') or {}
        width, height = int(large.get('width') or 0), int(large.get('height') or 1)
        if not web.get('url') or not usable(width, height):
            continue
        found.append({'source': 'cma', 'title': (art.get('title') or '')[:80], 'width': width, 'height': height,
                      'thumb': web['url'], 'original': large.get('url') or web['url']})
    return found


def search_met(keyword):
    query = urllib.parse.urlencode({'q': keyword, 'hasImages': 'true', 'limit': 8})
    ids = (get_json('https://collectionapi.metmuseum.org/public/collection/v1.1/search?' + query, 'met') or {}).get('objectIDs') or []

    def detail(object_id):
        data = get_json(f'https://collectionapi.metmuseum.org/public/collection/v1/objects/{object_id}', 'met') or {}
        if data.get('isPublicDomain') and data.get('primaryImageSmall'):
            return {'source': 'met', 'title': data.get('title', '')[:80], 'width': 0, 'height': 0,
                    'thumb': data['primaryImageSmall'], 'original': data.get('primaryImage') or data['primaryImageSmall']}
        return None

    with ThreadPoolExecutor(3) as pool:
        return [item for item in pool.map(detail, ids[:8]) if item]


def web_item(source, title, original, thumb, page, width=0, height=0, thumb_width=0):
    urls = [html.unescape(str(u or '')).strip() for u in (original, thumb, page)]
    if not all(urllib.parse.urlsplit(u).scheme in ('http', 'https') for u in urls):
        return None
    try:
        width, height = int(width or 0), int(height or 0)
    except (ValueError, TypeError):
        width, height = 0, 0
    if width and height and not usable(width, height):
        return None
    return {'source': source, 'title': html.unescape(re.sub('<[^>]+>', '', str(title or '')))[:100],
            'width': width, 'height': height, 'original': urls[0], 'thumb': urls[1], 'page': urls[2],
            'thumb_width': int(thumb_width) if str(thumb_width or '').isdigit() else 0}


class BingResults(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'iusc' not in (attrs.get('class') or '').split():
            return
        try:
            data = json.loads(attrs.get('m') or '{}')
            dims = urllib.parse.parse_qs(urllib.parse.urlsplit(attrs.get('href') or '').query)
            item = web_item('bing', data.get('t'), data.get('murl'), data.get('turl'), data.get('purl'),
                            dims.get('expw', [0])[0], dims.get('exph', [0])[0])
            if item:
                self.items.append(item)
        except (ValueError, TypeError, AttributeError):
            pass


def parse_bing(text):
    parser = BingResults()
    parser.feed(text)
    return parser.items


def parse_sogou(text):
    match = re.search(r'window\.__INITIAL_STATE__\s*=\s*', text)
    if not match:
        return []
    try:
        data, _ = json.JSONDecoder().raw_decode(text[match.end():])
        section = data.get('searchList') or {}
        if not isinstance(section, dict) or section.get('antispider'):
            return []
        rows = section.get('searchList') or []
    except (ValueError, TypeError, AttributeError):
        return []
    items = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        item = web_item('sogou', row.get('title'), row.get('oriPicUrl'), row.get('thumbUrl'), row.get('url'),
                        row.get('width'), row.get('height'), row.get('thumbWidth'))
        if item:
            items.append(item)
    return items


def search_web(source, keyword):
    with LOCK:
        if SEARCH_FAILURES.get(source, 0) >= 2:
            return []
    if source == 'bing':
        url = 'https://cn.bing.com/images/search?' + urllib.parse.urlencode({'q': keyword, 'form': 'HDRSC2'})
    else:
        url = 'https://pic.sogou.com/pics?' + urllib.parse.urlencode({'query': keyword})
    status, text = curl(url, deadline=API_DEADLINE)
    if status in (403, 429):
        with LOCK:
            SEARCH_FAILURES[source] = 2
        return []
    items = (parse_bing(text) if source == 'bing' else parse_sogou(text)) if status == 200 and text else []
    with LOCK:
        SEARCH_FAILURES[source] = 0 if items else SEARCH_FAILURES.get(source, 0) + 1
    return sorted(items, key=is_stock)[:15]


def is_stock(item):
    """原图或来源页属于商业图库（多带满幅水印）时排到后面；只降权，不删除。"""
    hosts = ' '.join(urllib.parse.urlsplit(item.get(k) or '').netloc.lower() for k in ('original', 'page'))
    return any(mark in hosts for mark in STOCK_HOSTS)


SEARCHERS = {'bing': lambda keyword: search_web('bing', keyword),
             'sogou': lambda keyword: search_web('sogou', keyword),
             'commons': search_commons, 'wiki': search_wiki, 'cma': search_cma, 'met': search_met, 'nasa': search_nasa}
FALLBACK = {'bing': ['sogou'], 'sogou': ['bing'], 'commons': ['wiki'], 'wiki': ['commons'],
            'cma': ['met', 'commons'], 'met': ['cma', 'commons'], 'nasa': ['commons']}


def parse_concept(spec):
    parts = [part.strip() for part in spec.split('|')]
    if len(parts) < 2 or not parts[1]:
        raise SystemExit(f'格式应为 "概念|关键词1,关键词2[|来源]"：{spec}')
    sources = [s.strip() for s in (parts[2] if len(parts) > 2 else 'commons').split(',') if s.strip()]
    unknown = [s for s in sources if s not in SEARCHERS]
    if unknown or not sources:
        raise SystemExit(f'未知或空来源 {unknown}，可选 bing、sogou、commons、wiki、cma、met、nasa')
    return {'name': parts[0], 'keywords': [k.strip() for k in parts[1].split(',') if k.strip()], 'sources': sources}


def gather(concept):
    """先按指定来源检索，再用备用来源补足；国外来源共用前 FOREIGN_BUDGET 秒，国内来源始终排在最后兜底。"""
    picked, seen = [], set()
    order = list(concept['sources'])
    for source in concept['sources']:
        order += [extra for extra in FALLBACK.get(source, []) if extra not in order]
    order += [extra for extra in DOMESTIC if extra not in order]
    for position, source in enumerate(order):
        if position >= len(concept['sources']) and len(picked) >= 3:
            break
        if source not in DOMESTIC and time.monotonic() >= FOREIGN_DEADLINE:
            continue
        keywords = concept['keywords']
        if source in ('bing', 'sogou'):
            keywords = sorted(keywords, key=lambda word: not bool(re.search(r'[\u4e00-\u9fff]', word)))
        for keyword in keywords:
            if time.monotonic() >= API_DEADLINE:
                return sorted(picked, key=is_stock)
            if source not in DOMESTIC and time.monotonic() >= FOREIGN_DEADLINE:
                break
            try:
                items = SEARCHERS[source](keyword) if source in SEARCHERS else []
            except (ValueError, KeyError, TypeError, RuntimeError) as error:
                print(f'{source} 返回格式异常：{type(error).__name__}；已跳过', flush=True)
                items = []
            for item in items:
                key = item.get('original') or item['thumb']
                if key not in seen:
                    seen.add(key)
                    item['fallback'] = position >= len(concept['sources'])
                    picked.append(item)
            if len(picked) >= PER_CONCEPT:
                return sorted(picked, key=is_stock)[:PER_CONCEPT]
            time.sleep(0.3)
    return sorted(picked, key=is_stock)


def draw_sheet(path, rows):
    from PIL import Image, ImageDraw, ImageFont
    try:
        font = ImageFont.load_default(size=15)
    except TypeError:
        font = ImageFont.load_default()
    columns = max([len(cells) for _, cells in rows] + [1])
    sheet = Image.new('RGB', (columns * CELL_W, len(rows) * (CELL_H + LABEL_H)), (24, 24, 28))
    draw = ImageDraw.Draw(sheet)
    for r, (letter, cells) in enumerate(rows):
        y = r * (CELL_H + LABEL_H)
        for c, (label, file, item) in enumerate(cells):
            x = c * CELL_W
            text = f'{label}  {item["width"]}x{item["height"]}  {item["source"]}' if item['width'] else f'{label}  {item["source"]}'
            if file:
                try:
                    image = Image.open(file).convert('RGB')
                    if not item['width']:
                        item['width'], item['height'] = image.size
                        text = f'{label}  {image.width}x{image.height}+  {item["source"]}'
                    image.thumbnail((CELL_W - 6, CELL_H - 6))
                    sheet.paste(image, (x + (CELL_W - image.width) // 2, y + LABEL_H + (CELL_H - image.height) // 2))
                except Exception:
                    file = None
            if not file:
                draw.text((x + 10, y + LABEL_H + CELL_H // 2), 'load failed', fill=(255, 120, 120), font=font)
            draw.rectangle([x, y, x + CELL_W - 2, y + LABEL_H - 2], fill=(0, 0, 0))
            draw.text((x + 6, y + 3), text, fill=(255, 255, 255), font=font)
    sheet.save(path, quality=82)


def fresh_dir(prefix):
    """auto 或裸前缀使用系统临时目录；显式父目录不静默改写。"""
    if str(prefix) == 'auto' or (not prefix.is_absolute() and prefix.parent == pathlib.Path('.')):
        return pathlib.Path(tempfile.mkdtemp(prefix=('edu-img' if str(prefix) == 'auto' else prefix.name) + '-'))
    prefix.parent.mkdir(parents=True, exist_ok=True)
    return pathlib.Path(tempfile.mkdtemp(prefix=prefix.name + '-', dir=str(prefix.parent)))


def command_search(prefix, specs):
    global API_DEADLINE, FOREIGN_DEADLINE
    concepts = [parse_concept(spec) for spec in specs]
    try:
        work = fresh_dir(prefix)
        (work / 'thumbs').mkdir()
    except OSError as error:
        print(f'无法创建找图目录：{error}；可用 search auto 使用系统临时目录。')
        return 2
    print(f'检索目录：{work}（下载时用这个目录）', flush=True)
    started = time.time()
    begin_network(SEARCH_BUDGET)
    API_DEADLINE = DEADLINE - min(10, SEARCH_BUDGET / 3)
    FOREIGN_DEADLINE = min(API_DEADLINE, time.monotonic() + FOREIGN_BUDGET)
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(gather, concepts))
    jobs = []
    for index, items in enumerate(results):
        letter = chr(ord('A') + index)
        for k, item in enumerate(items, 1):
            item['label'], item['concept'] = f'{letter}{k}', concepts[index]['name']
            jobs.append(item)

    try:
        from PIL import Image
        import io
    except ImportError:
        Image = None

    def download(item):
        urls = [item['thumb']]
        if item['source'] in ('commons', 'wiki'):
            urls.append(filepath_url(item['thumb'], 330))
        for url in urls:
            status, data = curl(url, binary=True)
            if status != 200 or not data:
                continue
            if Image is not None:
                try:
                    with Image.open(io.BytesIO(data)) as image:
                        image.verify()
                except (OSError, ValueError):
                    continue
            file = work / 'thumbs' / f'{item["label"]}.jpg'
            file.write_bytes(data)
            return file
        return None

    with ThreadPoolExecutor(6) as pool:
        files = list(pool.map(download, jobs))
    rows = []
    for index, items in enumerate(results):
        letter = chr(ord('A') + index)
        rows.append((letter, [(item['label'], files[jobs.index(item)], item) for item in items]))
    sheet = work / 'overview.jpg'
    try:
        if not jobs:
            sheet_note = '没有候选图，未生成总览图'
        else:
            draw_sheet(sheet, [row for row in rows if row[1]])
            sheet_note = str(sheet)
    except ImportError:
        sheet_note = '未安装 Pillow，未生成总览图；缩略图在 ' + str(work / 'thumbs')
    (work / 'candidates.json').write_text(json.dumps({item['label']: item for item in jobs}, ensure_ascii=False, indent=1),
                                          encoding='utf-8')
    print(f'总览图：{sheet_note}（用时 {time.time() - started:.1f} 秒）')
    with LOCK:
        health, dead = dict(HEALTH), sorted(DEAD)
    if dead:
        print('已熔断域名：' + '、'.join(dead) + '；其他域名仍可使用')
    limited = time.monotonic() >= API_DEADLINE
    unavailable = bool(health) and all(code != 200 for code in health.values())
    if limited or unavailable:
        print('已达找图预算或已尝试接口不可用；保留已有候选，不重复重试，缺图改用本地图片或自绘。')
    for index, items in enumerate(results):
        letter = chr(ord('A') + index)
        if items:
            extra = sum(1 for item in items if item.get('fallback'))
            print(f'{letter} {concepts[index]["name"]}：{len(items)} 张' + (f'（其中 {extra} 张来自备用来源）' if extra else ''))
        else:
            advice = '改用本地图片或自绘' if limited or unavailable else '可换关键词再试一次，或自绘'
            print(f'{letter} {concepts[index]["name"]}：无候选（{advice}）')
    return 3 if Image is None or not jobs or not any(files) else 0


def filepath_url(thumb, width):
    """由缩略图地址得到 Special:FilePath 地址（宽度小于原图时会跳到 thumb.wikimedia.org）。"""
    name = urllib.parse.unquote(thumb.split('?')[0].rsplit('/', 2)[-2])
    return f'https://commons.wikimedia.org/wiki/Special:FilePath/{urllib.parse.quote(name)}?width={width}'


def large_urls(item, width):
    """按优先顺序返回可尝试的地址；第二项表示是否需要缩小。不访问 upload.wikimedia.org 原图。"""
    if item['source'] in ('commons', 'wiki'):
        thumb = item['thumb'].split('?')[0]
        fit = [step for step in STEPS if step <= width and step < item['width']] or [STEPS[0]]
        urls = [thumb.replace('/330px-', f'/{fit[-1]}px-'), filepath_url(thumb, fit[-1])]
        if fit[-1] < min(width, item['width']) * 0.8:
            urls.insert(0, filepath_url(thumb, item['width']))
        if len(fit) > 1:
            urls.append(thumb.replace('/330px-', f'/{fit[-2]}px-'))
        return urls, False
    if item['source'] == 'nasa':
        sizes = item.get('sizes', {})
        return [(sizes.get('large') if width > 1280 else sizes.get('medium')) or sizes.get('large') or item['thumb']], False
    urls = [item.get('original') or item['thumb']]
    if item['source'] == 'sogou' and item.get('thumb_width', 0) >= min(width, item.get('width') or width) * 0.8:
        urls.insert(0, item['thumb'])
    return list(dict.fromkeys(urls + [item['thumb']])), True


def command_fetch(work, out, picks):
    candidates = json.loads((work / 'candidates.json').read_text(encoding='utf-8'))
    out.mkdir(parents=True, exist_ok=True)
    jobs = []
    for pick in picks:
        label, _, rest = pick.partition('=')
        name, _, size = rest.partition('@')
        if label not in candidates or not name:
            print(f'跳过 {pick}：格式应为 编号=名称[@宽度]，编号需在 candidates.json 中')
            continue
        jobs.append((label, name, int(size or 1280)))

    try:
        from PIL import Image
        import io
    except ImportError:
        print('缺 Pillow，无法可靠验证图片、缩放并转为 JPEG；保留候选，改用已有本地图片或自绘。')
        return 3
    begin_network(FETCH_BUDGET)

    def fetch(job):
        label, name, width = job
        urls, _ = large_urls(candidates[label], width)
        target = out / f'{name}.jpg'
        for url in urls:
            status, data = curl(url, timeout=15, binary=True)
            if status != 200 or not data:
                continue
            try:
                image = Image.open(io.BytesIO(data)).convert('RGB')
                if candidates[label]['source'] in ('bing', 'sogou') and not usable(image.width, image.height):
                    continue
                if image.width > width:
                    image = image.resize((width, round(image.height * width / image.width)))
                image.save(target, quality=85, optimize=True)
                return True, f'{label} → {target}（{image.width}x{image.height}，{target.stat().st_size // 1024} KB）'
            except (OSError, ValueError):
                continue
        return False, f'{label} → 未下载成功；不反复重试，改用本地图片或自绘'

    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(fetch, jobs))
    for _, line in results:
        print(line)
    return 0 if jobs and len(jobs) == len(picks) and all(ok for ok, _ in results) else 3


def command_probe():
    """可选接口诊断；只证明所测 API 的状态，不代表图像 CDN 可用。"""
    begin_network(10)
    names = list(PROBE_URLS)
    with ThreadPoolExecutor(len(names)) as pool:
        statuses = list(pool.map(lambda name: curl(PROBE_URLS[name])[0], names))
    for name, status in zip(names, statuses):
        print(f'{name}：HTTP {status}' if status else f'{name}：连接失败')
    print('仅为接口响应状态；HTTP 200 仍需验证 JSON 与实际图片下载，403/429 不是断网。')
    return 0 if 200 in statuses else 3


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')
    if hasattr(signal, 'SIGPIPE'):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    args = sys.argv[1:]
    if args[:1] == ['--doctor']:
        import importlib.util
        print(json.dumps({'curl': bool(shutil.which('curl')),
                          'pillow': importlib.util.find_spec('PIL') is not None}, ensure_ascii=False))
        return 0
    if not args or args[0] in ('-h', '--help') or args[0] not in ('search', 'fetch', 'probe'):
        print(__doc__)
        return 0
    if not shutil.which('curl'):
        print('缺 curl，跳过在线找图；改用已有本地图片或自绘。')
        return 3
    if args[0] == 'probe':
        return command_probe()
    if args[0] == 'search':
        if len(args) < 3:
            print(__doc__)
            return 1
        return command_search(pathlib.Path(args[1]), args[2:])
    if len(args) < 4:
        print(__doc__)
        return 1
    return command_fetch(pathlib.Path(args[1]), pathlib.Path(args[2]), args[3:])


if __name__ == '__main__':
    sys.exit(main())
