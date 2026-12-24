#!/usr/bin/env python3
"""把多文件课件打包成一个可离线使用的 HTML。

用法：python3 bundle.py <源目录> [输出文件]
  源目录：含 index.html 的开发目录（一般是 项目/src）；
  输出文件：默认是 src 的上一级目录中的 index.html（即 项目/index.html）。

打包内容：
- 外部样式表与普通脚本（Tailwind、图标字体、KaTeX 等）下载后内嵌；样式表里的字体转为内嵌数据，只保留 woff2。
- ES 模块：本地 js/ 模块、import map 中的库（Three.js、ECharts 等）、代码里 import('https://…') 的库，
  连同它们的依赖递归下载，再用 esbuild 合并成一段直接写在页面里的模块脚本（不用 import map，不生成 data: 脚本，
  WorkBuddy 预览面板等禁止 data: 脚本的环境也能运行）；源码的模块划分与写法不变。
  esbuild 优先使用已有缓存或 PATH；获准后加 --install-esbuild 下载（约 4MB，先用国内镜像）。
  缺 esbuild 且页面需要模块合并时停止，不生成预览面板无法运行的 data: 模块成品。
  python3 bundle.py --doctor 只报告本地打包能力，不联网。
- 页面末尾附一段检测：互动脚本 8 秒内没有运行时，在页面底部显示中文提示条。
- src/assets/ 下的文件（图片等）凡在 HTML、CSS、JS 中以完整路径字符串引用的，都内嵌为 data URL。
下载的库缓存在 ~/.cache/edu-html/，同一个库只下载一次；只用 curl 访问网络。
Tailwind 3.4.16 已随包放在 assets/，优先本地读取，无外网也能打包；其余资源共用 60 秒网络预算。
资源下载共用 60 秒网络预算，单次最多 8 秒；固定完整版本的 jsDelivr npm 资源先试国内同版本镜像。
同址失败本次不重复，打包或保存失败不覆盖旧成品；成功时原子替换。获准安装 esbuild 的两源下载各最多 15 秒。
修改课件时改源目录，再重新运行本脚本。

打包时把源文件（不含图片，图片从页面里取回）压缩后存入页面末尾，因此可以还原：
  python3 bundle.py --unpack <打包后的 index.html> [目标目录]
目标目录默认是 index.html 同级的 src/，已存在且不为空时不覆盖。
"""
import base64
import hashlib
import json
import mimetypes
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import urllib.parse
import urllib.request
import zipfile
import io
import platform
import tarfile
import tempfile
import time

NETWORK_BUDGET = 60
REQUEST_TIMEOUT = 8
CACHE = pathlib.Path(os.environ.get('EDU_HTML_CACHE') or pathlib.Path.home() / '.cache' / 'edu-html')
UA = 'edu-html/1.0 (classroom courseware)'
JSDELIVR = ('cdn.jsdelivr.net', 'fastly.jsdelivr.net', 'gcore.jsdelivr.net')
MIME = {'.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf', '.otf': 'font/otf',
        '.svg': 'image/svg+xml', '.webp': 'image/webp', '.avif': 'image/avif', '.json': 'application/json',
        '.glb': 'model/gltf-binary', '.mp3': 'audio/mpeg', '.mp4': 'video/mp4'}
TAG_RE = re.compile(r'<script\b[^>]*>.*?</script\s*>|<link\b[^>]*>', re.S | re.I)
IMPORTMAP_RE = re.compile(r'<script\b[^>]*type\s*=\s*["\']importmap["\'][^>]*>(.*?)</script\s*>', re.S | re.I)
SPEC_RE = re.compile(r'''(\bimport\s*\(\s*|\bfrom\s*|\bimport\s*)(["'`])([^"'`\n]+)\2''')
ASSET_RE = re.compile(r'''(["'(`])((?:\./|\.\./)*)assets/([^"'()`\s?#]+)''')
FONT_FACE_RE = re.compile(r'@font-face\s*\{[^}]*\}', re.I)
CSS_URL_RE = re.compile(r'url\(\s*([^)]+?)\s*\)', re.I)
ARCHIVE_TYPE = 'application/x-edu-html-src'
ESBUILD_VERSION = '0.24.2'
VENDOR = pathlib.Path(__file__).resolve().parent.parent / 'assets'
VENDORED = {'https://cdn.tailwindcss.com/3.4.16': 'tailwindcss-3.4.16.min.js'}
REGISTRIES = ('https://registry.npmmirror.com', 'https://registry.npmjs.org')
PLATFORMS = {('darwin', 'arm64'): 'darwin-arm64', ('darwin', 'x86_64'): 'darwin-x64',
             ('linux', 'x86_64'): 'linux-x64', ('linux', 'amd64'): 'linux-x64',
             ('linux', 'aarch64'): 'linux-arm64', ('linux', 'arm64'): 'linux-arm64',
             ('win32', 'amd64'): 'win32-x64', ('win32', 'x86_64'): 'win32-x64', ('win32', 'arm64'): 'win32-arm64'}
BUNDLE_SLOT = '<!--edu-html-module-bundle-->'
READY_FLAG = 'window.__eduHtmlReady = true;'
NOTICE = ('<script>setTimeout(function () {\n'
          '  if (window.__eduHtmlReady || !document.body) return;\n'
          '  var bar = document.createElement("div");\n'
          '  bar.id = "edu-html-notice"; bar.setAttribute("role", "alert");\n'
          '  bar.style.cssText = "position:fixed;left:0;right:0;bottom:0;z-index:2147483647;padding:12px 16px;'
          'background:#b91c1c;color:#fff;font:14px/1.6 system-ui,sans-serif";\n'
          '  bar.textContent = "课件的互动内容没有加载出来。请用 Chrome、Edge 或 Safari 直接打开 index.html；'
          '如仍不行，请把这条提示截图发给制作者。";\n'
          '  document.body.appendChild(bar);\n'
          '}, 8000);</script>')
ARCHIVE_RE = re.compile(r'<script type="' + re.escape(ARCHIVE_TYPE) + r'" id="edu-html-src">([A-Za-z0-9+/=]*)</script>')
DATA_RE = re.compile(r'data:[a-z0-9.+/-]+;base64,[A-Za-z0-9+/]+=*')


def attr(tag, name):
    match = re.search(rf'\b{name}\s*=\s*(["\'])(.*?)\1', tag, re.I | re.S) or \
        re.search(rf'\b{name}\s*=\s*([^\s>"\']+)', tag, re.I)
    if not match:
        return None
    return match.group(2) if match.lastindex == 2 else match.group(1)


def mime_of(path):
    suffix = pathlib.PurePosixPath(path).suffix.lower()
    return MIME.get(suffix) or mimetypes.guess_type('x' + suffix)[0] or 'application/octet-stream'


def js_data_url(code):
    encoded = re.sub(r'[%#\x00-\x1f]', lambda m: '%{:02X}'.format(ord(m.group(0))), code)
    return 'data:text/javascript;charset=utf-8,' + encoded


def find_esbuild():
    """返回 esbuild 可执行文件路径；没有时下载到缓存。失败返回 None。"""
    found = cached_esbuild()
    if found:
        return found
    system = 'win32' if sys.platform.startswith('win') else sys.platform
    name = PLATFORMS.get((system, platform.machine().lower()))
    if not name:
        return shutil.which('esbuild')
    folder = CACHE / f'esbuild-{ESBUILD_VERSION}-{name}'
    exe = folder / ('esbuild.exe' if system == 'win32' else 'esbuild')
    folder.mkdir(parents=True, exist_ok=True)
    archive = folder / 'package.tgz'
    member = 'package/esbuild.exe' if system == 'win32' else 'package/bin/esbuild'
    for registry in REGISTRIES:
        url = f'{registry}/@esbuild/{name}/-/{name}-{ESBUILD_VERSION}.tgz'
        try:
            result = subprocess.run(['curl', '-sL', '--fail', '--connect-timeout', '4', '--max-time', '15',
                                     '-o', str(archive), url], capture_output=True, timeout=16)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if result.returncode or not archive.is_file():
            continue
        try:
            with tarfile.open(archive) as tar:
                data = tar.extractfile(member).read()
        except Exception:
            continue
        exe.write_bytes(data)
        exe.chmod(0o755)
        archive.unlink(missing_ok=True)
        try:
            check = subprocess.run([str(exe), '--version'], capture_output=True, text=True,
                                   encoding='utf-8', errors='replace', timeout=5)
            if check.returncode == 0:
                return str(exe)
        except (OSError, subprocess.TimeoutExpired):
            pass
        exe.unlink(missing_ok=True)
    return shutil.which('esbuild')


def cached_esbuild():
    """只看已有的 esbuild（环境变量、缓存目录、PATH），不下载。供 --doctor 用。"""
    custom = os.environ.get('EDU_HTML_ESBUILD')
    if custom and pathlib.Path(custom).is_file():
        return custom
    system = 'win32' if sys.platform.startswith('win') else sys.platform
    name = PLATFORMS.get((system, platform.machine().lower()))
    if name:
        exe = CACHE / f'esbuild-{ESBUILD_VERSION}-{name}' / ('esbuild.exe' if system == 'win32' else 'esbuild')
        if exe.is_file():
            return str(exe)
    return shutil.which('esbuild')


def find_tag(html, pattern, last=False):
    """在原文上不区分大小写地查找标签位置（不用 lower()：个别字符转小写后长度会变，位置会错开）。"""
    found = -1
    for match in re.finditer(pattern, html, re.I):
        found = match.start()
        if not last:
            break
    return found


def escape_script(code):
    """让代码可以安全放进 <script>：拆开 </script，并把 <!-- 写成 \\x3C!--，避免 HTML 解析器提前结束脚本。"""
    code = code.replace('<!--', '\\x3C!--')
    return re.sub(r'</(script)', lambda match: '<\\/' + match.group(1), code, flags=re.I)


def is_url_like(spec):
    return spec.startswith(('./', '../', '/')) or re.match(r'^[a-z][a-z0-9+.-]*:', spec, re.I)


class Bundler:
    def __init__(self, src, esbuild=None):
        self.src = src.resolve()
        self.esbuild = esbuild
        self.entries = []
        self.origins = {}
        self.page_url = (self.src / 'index.html').as_uri()
        self.warnings = []
        self.libraries = []
        self.local_modules = 0
        self.local_other = 0
        self.inlined_files = set()
        self.orig_map = {}
        self.modules = {}
        self.codes = {}
        self.data_cache = {}
        self.assets = {}
        self.deadline = time.monotonic() + NETWORK_BUDGET
        self.failed_urls = set()

    def warn(self, message):
        if message not in self.warnings:
            self.warnings.append(message)

    # ---------- 读取与下载 ----------
    def fetch(self, url):
        """返回 (内容字节, 最终地址)。本地文件直接读取，远程文件经缓存下载。"""
        if url.startswith('file:'):
            path = pathlib.Path(urllib.request.url2pathname(urllib.parse.urlsplit(url).path))
            return path.read_bytes(), url
        local = VENDOR / VENDORED[url] if url in VENDORED else None
        if local is not None and local.is_file() and local.stat().st_size:
            return local.read_bytes(), url
        CACHE.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha1(url.encode()).hexdigest()
        body, where = CACHE / f'{digest}.bin', CACHE / f'{digest}.url'
        if body.exists() and where.exists():
            return body.read_bytes(), where.read_text(encoding='utf-8')
        if url in self.failed_urls:
            raise RuntimeError(f'本次已下载失败，不再重试：{url}')
        parts = urllib.parse.urlsplit(url)
        candidates = [url]
        if parts.netloc in JSDELIVR:
            match = re.fullmatch(r'/npm/((?:@[^/]+/)?[^/@]+)@(\d+\.\d+\.\d+(?:-[\w.-]+)?)/(.+)', parts.path)
            if match and not parts.query:
                package, version, resource = match.groups()
                candidates.insert(0, f'https://registry.npmmirror.com/{package}/{version}/files/{resource}')
            candidates += [urllib.parse.urlunsplit(parts._replace(netloc=host)) for host in JSDELIVR if host != parts.netloc]
        with tempfile.TemporaryDirectory(prefix='download-', dir=CACHE) as tmp:
            temp = pathlib.Path(tmp) / 'resource.part'
            for candidate in candidates:
                left = min(REQUEST_TIMEOUT, self.deadline - time.monotonic())
                if left <= 0:
                    break
                if candidate in self.failed_urls:
                    continue
                try:
                    result = subprocess.run(
                        ['curl', '-sL', '--fail', '--connect-timeout', str(min(4, left)), '--max-time', str(left),
                         '-A', UA, '-o', str(temp), '-w', '%{url_effective}', candidate],
                        capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=left + 0.5)
                    if result.returncode == 0 and temp.exists() and temp.stat().st_size:
                        if temp.read_bytes()[:512].lstrip().lower().startswith((b'<!doctype html', b'<html')):
                            raise ValueError('返回了 HTML 而不是资源')
                        final = url if candidate != url else (result.stdout.strip() or url)
                        temp.replace(body)
                        where.write_text(final, encoding='utf-8')
                        return body.read_bytes(), final
                except (OSError, ValueError, subprocess.TimeoutExpired):
                    pass
                self.failed_urls.add(candidate)
        self.failed_urls.add(url)
        raise RuntimeError(f'下载失败或已达 {NETWORK_BUDGET} 秒总预算：{url}')

    def data_url(self, url):
        if url not in self.data_cache:
            data, _ = self.fetch(url)
            path = urllib.parse.urlsplit(url).path
            self.data_cache[url] = f'data:{mime_of(path)};base64,' + base64.b64encode(data).decode()
            if url.startswith('file:'):
                self.inlined_files.add(url)
        return self.data_cache[url]

    # ---------- 本地资源 ----------
    def inline_assets(self, text):
        def replace(match):
            quote, _, rel = match.groups()
            path = self.src / 'assets' / urllib.parse.unquote(rel)
            if rel.endswith('/'):
                self.warn(f'引用的文件不存在：assets/{rel}…（路径被拼接，改为完整路径字符串才能内嵌）')
                return match.group(0)
            if not path.is_file():
                self.warn(f'引用的文件不存在：assets/{rel}')
                return match.group(0)
            data = self.data_url(path.as_uri())
            paths = self.assets.setdefault(hashlib.sha1(data.encode()).hexdigest(), [])
            if path.relative_to(self.src).as_posix() not in paths:
                paths.append(path.relative_to(self.src).as_posix())
            return quote + data
        return ASSET_RE.sub(replace, text)

    def archive(self, html):
        """把源文件（assets/ 除外）与图片对照表压缩后放进页面末尾，供 --unpack 还原。"""
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for path in sorted(self.src.rglob('*')):
                rel = path.relative_to(self.src)
                if path.is_file() and rel.parts[0] != 'assets' and not any(part.startswith('.') for part in rel.parts):
                    zf.write(path, rel.as_posix())
            manifest = {'version': 1, 'assets': self.assets, 'page': hashlib.sha1(html.encode()).hexdigest()}
            zf.writestr('.edu-html.json', json.dumps(manifest, ensure_ascii=False))
        block = f'<script type="{ARCHIVE_TYPE}" id="edu-html-src">' + base64.b64encode(buffer.getvalue()).decode() + '</script>'
        position = find_tag(html, r'</body\s*>', last=True)
        return html[:position] + block + html[position:] if position >= 0 else html + block

    # ---------- 样式表 ----------
    def process_css(self, css, base):
        if base.startswith('file:'):
            css = self.inline_assets(css)

        def font_face(match):
            block = match.group(0)
            urls = [u.strip('\'" ') for u in CSS_URL_RE.findall(block)]
            urls = [u for u in urls if not u.startswith('data:')]
            pick = next((u for u in urls if '.woff2' in u.lower()), None) or \
                next((u for u in urls if re.search(r'\.(woff|ttf|otf)\b', u, re.I)), None)
            if not pick:
                return block
            try:
                data = self.data_url(urllib.parse.urljoin(base, pick))
            except Exception:
                self.warn(f'字体下载失败：{pick}')
                return block
            kind = {'woff2': 'woff2', 'woff': 'woff', 'ttf': 'truetype', 'otf': 'opentype'}[
                re.search(r'\.(woff2|woff|ttf|otf)\b', pick, re.I).group(1).lower()]
            block = re.sub(r'src\s*:[^;}]*;?', '', block)
            return block.replace('{', '{src:url(' + data + ') format("' + kind + '");', 1)

        css = FONT_FACE_RE.sub(font_face, css)

        def other(match):
            value = match.group(1).strip('\'" ')
            if not value or value.startswith(('data:', '#')):
                return match.group(0)
            try:
                return 'url("' + self.data_url(urllib.parse.urljoin(base, value)) + '")'
            except Exception:
                self.warn(f'样式表引用的文件无法内嵌：{value}')
                return match.group(0)

        css = CSS_URL_RE.sub(other, css)
        if re.search(r'@import\b', css):
            self.warn('样式表中的 @import 未内嵌，请改为在 index.html 中直接 <link>')
        return css

    # ---------- ES 模块 ----------
    def resolve_bare(self, spec):
        if spec in self.orig_map:
            return self.orig_map[spec]
        prefixes = [key for key in self.orig_map if key.endswith('/') and spec.startswith(key)]
        if not prefixes:
            return None
        best = max(prefixes, key=len)
        return self.orig_map[best] + spec[len(best):]

    def module_key(self, url, bare=None):
        if url in self.modules:
            return self.modules[url]
        if self.esbuild:
            key = f'./m{len(self.modules)}.js'
        elif bare:
            key = bare
        elif url.startswith('file:'):
            path = pathlib.Path(urllib.request.url2pathname(urllib.parse.urlsplit(url).path))
            try:
                key = '@edu/' + path.relative_to(self.src).as_posix()
            except ValueError:
                key = '@edu/' + path.name
        else:
            parts = urllib.parse.urlsplit(url)
            key = '@lib/' + parts.netloc + parts.path
        while key in self.codes:
            key += '_'
        self.modules[url] = key
        self.codes[key] = ''
        self.origins[key] = url.split('/src/', 1)[-1] if url.startswith('file:') else url
        data, final = self.fetch(url)
        code = data.decode('utf-8')
        if url.startswith('file:'):
            self.local_modules += 1
            code = self.inline_assets(code)
        elif not any(final.split('?')[0].startswith(lib.rsplit('/', 1)[0]) for lib in self.libraries):
            self.libraries.append(final)
        self.codes[key] = self.rewrite(code, final)
        return key

    def rewrite(self, code, base):
        def replace(match):
            prefix, quote, spec = match.groups()
            if spec.startswith('data:') or (quote == '`' and '${' in spec):
                return match.group(0)
            if is_url_like(spec):
                if not (spec.startswith(('./', '../', '/', 'http://', 'https://'))):
                    return match.group(0)
                url = urllib.parse.urljoin(base, spec)
                bare = None
            else:
                target = self.resolve_bare(spec)
                if not target:
                    return match.group(0)
                url = urllib.parse.urljoin(self.page_url, target)
                bare = spec
            try:
                key = self.module_key(url, bare)
            except Exception as error:
                self.warn(f'模块无法内嵌：{spec}（{str(error)[:80]}）')
                return match.group(0)
            return prefix + quote + key + quote
        return SPEC_RE.sub(replace, code)

    # ---------- HTML ----------
    def tag(self, match):
        tag = match.group(0)
        head = tag.split('>', 1)[0].lower()
        if head.startswith('<link'):
            rel = (attr(tag, 'rel') or '').lower()
            href = attr(tag, 'href')
            if rel in ('preconnect', 'dns-prefetch', 'preload', 'modulepreload', 'prefetch'):
                return ''
            if 'stylesheet' in rel and href and not href.startswith('data:'):
                url = urllib.parse.urljoin(self.page_url, href)
                try:
                    data, final = self.fetch(url)
                except Exception:
                    self.warn(f'样式表无法内嵌：{href}')
                    return tag
                if not url.startswith('file:'):
                    self.libraries.append(final)
                else:
                    self.local_other += 1
                css = self.process_css(data.decode('utf-8'), final)
                return '<style>' + re.sub(r'</style', r'<\\/style', css, flags=re.I) + '</style>'
            return tag
        kind = (attr(tag, 'type') or '').lower()
        src = attr(tag, 'src')
        if kind == 'module':
            if src:
                url = urllib.parse.urljoin(self.page_url, src)
                try:
                    key = self.module_key(url)
                except Exception as error:
                    self.warn(f'模块无法内嵌：{src}（{str(error)[:80]}）')
                    return tag
                if self.esbuild:
                    self.entries.append(key)
                    return BUNDLE_SLOT if len(self.entries) == 1 else ''
                return f'<script type="module">{READY_FLAG}import "{key}";</script>'
            body = tag[tag.index('>') + 1:find_tag(tag, r'</script\s*>', last=True)]
            code = self.rewrite(self.inline_assets(body), self.page_url)
            if self.esbuild:
                key = f'./e{len(self.entries)}.js'
                self.codes[key] = code
                self.origins[key] = 'index.html 中的内联模块'
                self.entries.append(key)
                return BUNDLE_SLOT if len(self.entries) == 1 else ''
            return '<script type="module">' + code + '</script>'
        if src and kind in ('', 'text/javascript', 'application/javascript'):
            url = urllib.parse.urljoin(self.page_url, src)
            try:
                data, final = self.fetch(url)
            except Exception:
                self.warn(f'脚本无法内嵌：{src}')
                return tag
            if not url.startswith('file:'):
                self.libraries.append(final)
            code = data.decode('utf-8')
            if url.startswith('file:'):
                self.local_other += 1
                code = self.inline_assets(code)
            return '<script>' + escape_script(code) + '</script>'
        return tag

    def build(self):
        html = (self.src / 'index.html').read_text(encoding='utf-8')
        for block in IMPORTMAP_RE.findall(html):
            try:
                self.orig_map.update(json.loads(block).get('imports', {}))
            except ValueError:
                self.warn('import map 不是合法 JSON，已忽略')
        html = IMPORTMAP_RE.sub('', html)
        html = self.inline_assets(html)
        html = TAG_RE.sub(self.tag, html)
        if self.esbuild and self.entries:
            html = html.replace(BUNDLE_SLOT, '<script type="module">' + READY_FLAG + '\n' + escape_script(self.merge()) + '</script>', 1)
        elif self.codes:
            mapping = {key: js_data_url(code) for key, code in self.codes.items()}
            payload = json.dumps({'imports': mapping}, ensure_ascii=False).replace('<', '\\u003c')
            importmap = f'<script type="importmap">{payload}</script>'
            position = find_tag(html, r'<script type="module"')
            html = html[:position] + importmap + html[position:] if position >= 0 else html.replace('</head>', importmap + '</head>', 1)
        if self.codes or self.entries:
            position = find_tag(html, r'</body\s*>', last=True)
            html = html[:position] + NOTICE + html[position:] if position >= 0 else html + NOTICE
        markup = re.sub(r'(<script\b[^>]*>).*?(</script\s*>)', r'\1\2', html, flags=re.S | re.I)
        for found in re.findall(r'<(?!a\b)[a-z]+[^>]*\s(?:src|href)\s*=\s*["\'](https?://[^"\']+)', markup, re.I):
            self.warn(f'仍需联网：{found[:100]}')
        for found in re.findall(r'url\(\s*["\']?(https?://[^"\')]+)', markup, re.I):
            self.warn(f'仍需联网：{found[:100]}')
        return html

    def merge(self):
        """把全部模块写入临时目录，用 esbuild 合并成一段 ES 模块代码。"""
        with tempfile.TemporaryDirectory(prefix='edu-html-bundle-') as tmp:
            work = pathlib.Path(tmp)
            for key, code in self.codes.items():
                (work / key[2:]).write_text(code, encoding='utf-8')
            (work / 'entry.js').write_text(''.join(f'import "{key}";\n' for key in self.entries), encoding='utf-8')
            result = subprocess.run([self.esbuild, 'entry.js', '--bundle', '--format=esm', '--charset=utf8',
                                     '--log-level=error', '--minify-whitespace', '--external:http://*', '--external:https://*'],
                                    cwd=work, capture_output=True, text=True, encoding='utf-8')
            if result.returncode:
                message = result.stderr
                for key, origin in self.origins.items():
                    message = message.replace(key[2:], origin)
                raise MergeError(message.strip())
            return result.stdout


class MergeError(Exception):
    pass


def unpack(page, target):
    if not page.is_file():
        print(f'找不到 {page}')
        return 2
    if target.exists() and any(target.iterdir()):
        print(f'{target} 已存在且不为空：直接修改它即可；确需还原时请指定一个新目录。')
        return 2
    html = page.read_text(encoding='utf-8')
    match = ARCHIVE_RE.search(html)
    if not match:
        print('这个文件里没有源文件存档（不是由 bundle.py 打包，或打包于 V35 之前），无法还原。')
        return 1
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(match.group(1)))) as zf:
        manifest = json.loads(zf.read('.edu-html.json'))
        target.mkdir(parents=True, exist_ok=True)
        count = 0
        for name in zf.namelist():
            if name == '.edu-html.json':
                continue
            path = (target / name).resolve()
            if not path.is_relative_to(target.resolve()):
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(zf.read(name))
            count += 1
    page_html = html[:match.start()] + html[match.end():]
    restored = set()
    for found in DATA_RE.finditer(page_html):
        for rel in manifest['assets'].get(hashlib.sha1(found.group(0).encode()).hexdigest(), []):
            if rel in restored:
                continue
            path = (target / rel).resolve()
            if not path.is_relative_to(target.resolve()):
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(base64.b64decode(found.group(0).split(',', 1)[1]))
            restored.add(rel)
    print(f'已还原到 {target}：源文件 {count} 个，图片等 {len(restored)} 个。')
    missing = {rel for paths in manifest['assets'].values() for rel in paths} - restored
    if missing:
        print(f'注意：{len(missing)} 个图片未能取回（打包后被改动或删除）：{"、".join(sorted(missing)[:5])}')
    if hashlib.sha1(page_html.encode()).hexdigest() != manifest.get('page'):
        print('注意：打包后 index.html 被直接修改过，还原的是打包时的源文件；这些修改需要在源文件中重新做一遍。')
    return 0


def doctor():
    """仅报告已有打包能力；路径存在不等于已验证可执行，不推断下载可用性。"""
    has_curl = bool(shutil.which('curl'))
    esbuild = cached_esbuild()
    notes = []
    if not has_curl:
        notes.append('缺 curl：仅本地或已有缓存资源可打包；需要下载的资源会报错')
    if not esbuild:
        notes.append('缺 esbuild：无模块页面可打包；需合并 ES 模块时退出 3。获准后加 --install-esbuild 下载')
    print(json.dumps({'python': '.'.join(map(str, sys.version_info[:3])), 'curl': has_curl,
                      'esbuild': esbuild or 'missing', 'notes': notes}, ensure_ascii=False))
    return 0


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')
    if hasattr(signal, 'SIGPIPE'):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    args = sys.argv[1:]
    if args[:1] == ['--doctor']:
        return doctor()
    if not args or args[0] in ('-h', '--help'):
        print(__doc__)
        return 0
    if args[0] == '--unpack':
        if len(args) < 2:
            print(__doc__)
            return 2
        page = pathlib.Path(args[1]).resolve()
        target = pathlib.Path(args[2]).resolve() if len(args) > 2 else page.parent / 'src'
        return unpack(page, target)
    allow_install = '--install-esbuild' in args
    args = [arg for arg in args if arg != '--install-esbuild']
    if not args:
        print(__doc__)
        return 2
    src = pathlib.Path(args[0]).resolve()
    if not (src / 'index.html').is_file():
        print(f'找不到 {src / "index.html"}')
        return 2
    if len(args) > 1:
        out = pathlib.Path(args[1]).resolve()
    elif src.name == 'src':
        out = src.parent / 'index.html'
    else:
        print('源目录不叫 src 时请指定输出文件，例如：python3 bundle.py site out/index.html')
        return 2
    markup = (src / 'index.html').read_text(encoding='utf-8')
    needs_modules = any((attr(tag.group(), 'type') or '').lower() == 'module' for tag in TAG_RE.finditer(markup))
    esbuild = cached_esbuild()
    if needs_modules and not esbuild and allow_install and shutil.which('curl'):
        esbuild = find_esbuild()
    if needs_modules and not esbuild:
        print('打包未完成：缺 esbuild，未写入输出文件（已有输出保持不变）。保留 src/；获准后加 --install-esbuild 重跑。')
        return 3
    bundler = Bundler(src, esbuild)
    try:
        html = bundler.archive(bundler.build())
    except MergeError as error:
        print('模块合并失败，未生成 index.html。请按下面的位置修改 src/ 后重新打包：')
        for line in str(error).splitlines()[:30]:
            print('  ' + line)
        return 1
    except OSError as error:
        print(f'打包失败，上一版成品保持不变：{error}')
        return 1

    for warning in bundler.warnings:
        print(f'注意：{warning}')
    if any(w.startswith(('引用的文件不存在', '模块无法内嵌', '脚本无法内嵌', '样式表无法内嵌', '仍需联网',
                         '字体下载失败', '样式表引用的文件无法内嵌', '样式表中的 @import')) for w in bundler.warnings):
        print('打包失败：未更新输出文件，上一版成品保持不变。请修正上述资源问题后重跑。')
        return 1
    pending = None
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n',
                                         prefix='.' + out.name + '-', suffix='.tmp', dir=out.parent, delete=False) as file:
            pending = pathlib.Path(file.name)
            file.write(html)
        mode_source = out if out.exists() else src / 'index.html'
        pending.chmod(mode_source.stat().st_mode & 0o777)
        os.replace(pending, out)
    except OSError as error:
        busy = isinstance(error, PermissionError) or getattr(error, 'errno', None) in (13, 16, 32)
        print('无法保存成品，未替换上一版：输出文件正被其他程序占用，请先关闭正在打开的 index.html 再重试。'
              if busy else f'无法保存成品，未替换上一版：{error}')
        return 1
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)
    size = out.stat().st_size / 1048576
    print(f'已打包：{out}（{size:.1f} MB）')
    names = sorted({'tailwindcss' if 'tailwindcss.com' in lib else re.sub(r'^https?://[^/]+/(npm/)?', '', lib).split('/')[0]
                    for lib in bundler.libraries})
    print(f'内嵌库：{"、".join(names) or "无"}；本地模块 {bundler.local_modules} 个；'
          f'本地样式与普通脚本 {bundler.local_other} 个；本地图片等文件 {len(bundler.inlined_files)} 个')
    return 0


if __name__ == '__main__':
    sys.exit(main())
