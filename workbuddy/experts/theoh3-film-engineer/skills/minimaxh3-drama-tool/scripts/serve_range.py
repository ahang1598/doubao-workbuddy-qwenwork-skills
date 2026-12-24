# -*- coding: utf-8 -*-
"""带 HTTP Range 支持的静态服务器，用于本地预览视频清单页。

用法: python _serve.py <根目录> <端口>
支持 Range 请求，video 元素可拖动进度条。
"""
import os
import re
import sys
import socket
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


class RangeHandler(SimpleHTTPRequestHandler):
    extensions_map = dict(SimpleHTTPRequestHandler.extensions_map)
    extensions_map.update({
        ".mp4": "video/mp4", ".m4v": "video/mp4", ".m4a": "audio/mp4",
        ".webm": "video/webm", ".json": "application/json",
        ".md": "text/markdown; charset=utf-8", ".txt": "text/plain; charset=utf-8",
    })

    protocol_version = "HTTP/1.1"
    quiet = True

    # ---------- 日志 ----------
    def log_message(self, fmt, *args):
        if not self.quiet:
            sys.stderr.write("[serve] %s\n" % (fmt % args))

    def log_error(self, fmt, *args):
        if not self.quiet:
            sys.stderr.write("[serve-err] %s\n" % (fmt % args))

    # ---------- 响应头 ----------
    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _guess(self, path):
        return self.guess_type(path)

    # ---------- 核心：支持 Range 的响应头 ----------
    def send_head(self):
        path = self.translate_path(self.path)
        if os.path.isdir(path):
            path = os.path.join(path, "index.html")
        if not os.path.isfile(path):
            self.send_error(404, "File not found")
            return None

        try:
            fsize = os.path.getsize(path)
        except OSError:
            self.send_error(404, "File not found")
            return None

        ctype = self._guess(path)
        start, end, status = 0, fsize - 1, 200

        rng = self.headers.get("Range")
        if rng:
            m = re.match(r"bytes=(\d*)-(\d*)\s*$", rng.strip())
            if m:
                g1, g2 = m.group(1), m.group(2)
                if g1:
                    start = int(g1)
                    if g2:
                        end = min(int(g2), fsize - 1)
                elif g2:
                    start = max(0, fsize - int(g2))
                if start > end or start >= fsize:
                    self.send_response(416)
                    self.send_header("Content-Range", "bytes */%d" % fsize)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return None
                status = 206

        try:
            f = open(path, "rb")
        except OSError:
            self.send_error(404, "File not found")
            return None

        try:
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(end - start + 1))
            if status == 206:
                self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, fsize))
            self.end_headers()
        except Exception:
            f.close()
            raise

        f.seek(start)
        return f, end - start + 1

    # ---------- 发送 ----------
    def do_GET(self):
        res = self.send_head()
        if res is None:
            return
        f, left = res
        try:
            while left > 0:
                buf = f.read(min(256 * 1024, left))
                if not buf:
                    break
                self.wfile.write(buf)
                left -= len(buf)
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, socket.timeout):
            # 浏览器拖动/切换播放时会主动断开，属正常现象，不打日志
            pass
        finally:
            f.close()

    def do_HEAD(self):
        res = self.send_head()
        if res is None:
            return
        f, _ = res
        f.close()


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8777
    os.chdir(root)
    srv = Server(("127.0.0.1", port), RangeHandler)
    sys.stderr.write("[serve] root=%s\n[serve] open http://127.0.0.1:%d/\n" % (root, port))
    sys.stderr.flush()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
