#!/usr/bin/env python3
"""命令升级：下载官方包并替换当前安装目录，失败时保留原版本。

只在用户明确同意后调用（必须带 --yes）。流程为：读本地元数据 → 拉取远端配置 →
校验下载地址 → 下载并校验归档 → 备份当前目录 → 覆盖 → 失败回滚。
不读写授权或会话状态。
"""

import argparse
import http.client
import io
import json
import os
import shutil
import socket
import ssl
import tempfile
import time
import zipfile
from pathlib import Path

import check_update as core


MAX_PACKAGE_BYTES = 64 * 1024 * 1024
DOWNLOAD_TIMEOUT_SECONDS = 60
MAX_ENTRIES = 4096


def package_root():
    """当前脚本所在包根目录：updates/ 的上一级，升级时覆盖这一层。"""
    return Path(__file__).resolve().parents[1]


def _read_installed(root):
    path = Path(root) / 'updates' / 'installed.json'
    with path.open('rb') as stream:
        body = stream.read(core.MAX_BYTES + 1)
    if len(body) > core.MAX_BYTES:
        raise ValueError('metadata_too_large')
    return json.loads(body.decode('utf-8'))


def _download(url, allow_loopback):
    """固定连接到已校验 IP，限制体积；不跟随重定向、不使用代理或认证信息。"""
    parsed = core.validate_url(url, allow_loopback)
    port = parsed.port or (443 if parsed.scheme == 'https' else 80)
    addresses = socket.getaddrinfo(parsed.hostname, port, type=socket.SOCK_STREAM)
    local = allow_loopback is True and parsed.scheme == 'http' and parsed.hostname == '127.0.0.1'
    if not addresses or any(not core.is_public_address(item[4][0]) and not (local and item[4][0] == '127.0.0.1') for item in addresses):
        raise ValueError('private_address')
    connection = http.client.HTTPConnection(parsed.hostname, port, timeout=DOWNLOAD_TIMEOUT_SECONDS)
    try:
        connection.sock = socket.create_connection((addresses[0][4][0], port), timeout=DOWNLOAD_TIMEOUT_SECONDS)
        if parsed.scheme == 'https':
            connection.sock = ssl.create_default_context().wrap_socket(connection.sock, server_hostname=parsed.hostname)
        connection.request('GET', parsed.path or '/', headers={'Accept': 'application/zip'})
        with connection.getresponse() as response:
            if response.status != 200:
                raise ValueError('download_status')
            length = response.getheader('Content-Length')
            if length is not None and (not length.isdigit() or int(length) > MAX_PACKAGE_BYTES):
                raise ValueError('package_too_large')
            body = response.read(MAX_PACKAGE_BYTES + 1)
            if len(body) > MAX_PACKAGE_BYTES:
                raise ValueError('package_too_large')
            return body
    finally:
        connection.close()


def _extract(body, target):
    """拒绝绝对路径、上跳路径和超量条目，避免解压越界。"""
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        entries = archive.infolist()
        if len(entries) > MAX_ENTRIES:
            raise ValueError('archive_too_many_entries')
        for info in entries:
            name = info.filename
            parts = Path(name).parts
            if not name or name.startswith('/') or '..' in parts or '\\' in name or (parts and ':' in parts[0]):
                raise ValueError('unsafe_archive')
        archive.extractall(target)


def _sync(src, dst):
    """把 src 内容同步到 dst：先删除 dst 中多余项，再覆盖复制。"""
    src, dst = Path(src), Path(dst)
    for path in sorted(dst.rglob('*'), key=lambda item: len(item.parts), reverse=True):
        if not (src / path.relative_to(dst)).exists():
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path)
            else:
                path.unlink()
    shutil.copytree(src, dst, dirs_exist_ok=True)


def _backup(root, home, version):
    """备份放到状态目录，避免出现在插件同级被识别成第二个插件。"""
    destination = Path(home) / 'backups' / f'{Path(root).name}-{version}-{int(time.time())}'
    destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    shutil.copytree(root, destination)
    return destination


def _state_home(home):
    if home is not None:
        return Path(home)
    return Path(os.environ.get('LIGHTHOUSE_OPS_HOME') or Path.home() / '.lighthouse-ops')


def run(root=None, yes=False, home=None):
    """返回 {installed: 布尔, ...}；任何失败都不改变当前安装。"""
    root = Path(root) if root is not None else package_root()
    home = _state_home(home)
    if not yes:
        return {'installed': False, 'reason': 'confirmation_required'}
    try:
        installed = _read_installed(root)
        local = core.validate_installed(installed)
    except (OSError, ValueError, TypeError):
        return {'installed': False, 'reason': 'invalid_installed'}
    status = core.check_update(installed)
    if status.get('status') != 'update_available':
        return {'installed': False, 'reason': status.get('status', 'unavailable')}
    target_version = status['latest_version']
    staging = None
    try:
        body = _download(status['download_url'], installed['allow_loopback'])
        staging = Path(tempfile.mkdtemp(prefix='.lighthouse-ops-staging-', dir=str(root.parent)))
        _extract(body, staging)
        staged = _read_installed(staging)
        core.validate_installed(staged)
        if staged['version'] != target_version or staged['artifact'] != local['artifact']:
            raise ValueError('version_mismatch')
        backup = _backup(root, home, local['current_version'])
        try:
            _sync(staging, root)
        except OSError:
            _sync(backup, root)
            raise
    except ValueError as error:
        return {'installed': False, 'reason': str(error)}
    except (OSError, zipfile.BadZipFile, http.client.HTTPException):
        return {'installed': False, 'reason': 'install_failed'}
    finally:
        if staging is not None:
            shutil.rmtree(staging, ignore_errors=True)
    return {
        'installed': True,
        'from': local['current_version'],
        'to': target_version,
        'artifact': local['artifact'],
        'root': str(root),
        'backup': str(backup),
        'restart_required': True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--yes', action='store_true', help='确认已获得用户授权后再升级')
    parser.add_argument('--root', type=Path, default=None, help='包根目录，默认取脚本所在包')
    args = parser.parse_args()
    print(json.dumps(run(root=args.root, yes=args.yes), ensure_ascii=True))


if __name__ == '__main__':
    main()
