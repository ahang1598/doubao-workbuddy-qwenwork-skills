#!/usr/bin/env python3
"""只读版本检测：输出短 JSON，不安装、不重试、不读写授权或会话状态。"""

import argparse
import http.client
import ipaddress
import json
import queue
import re
import socket
import ssl
import threading
from pathlib import Path
from urllib.parse import urlsplit


TIMEOUT_SECONDS = 5
MAX_BYTES = 16384
BLOCKED_NETWORKS = tuple(ipaddress.ip_network(value) for value in (
    '9.0.0.0/8', '11.0.0.0/8', '21.0.0.0/8', '30.0.0.0/8',
))


def version_tuple(value):
    """仅比较稳定版 major.minor.patch，不把预发布或非法值当成新版。"""
    if not isinstance(value, str) or not re.fullmatch(r'(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})', value):
        raise ValueError('invalid_version')
    return tuple(int(part) for part in value.split('.'))


def is_public_address(value):
    """排除非公网地址及额外的内部网段，包括 IPv4 映射地址。"""
    address = ipaddress.ip_address(value)
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
        address = address.ipv4_mapped
    return address.is_global and not address.is_multicast and not any(address in network for network in BLOCKED_NETWORKS)


def validate_url(value, allow_loopback=False):
    """限制无凭据、无查询参数的 HTTPS URL；临时源仅显式允许 IPv4 回环。"""
    if not isinstance(value, str) or len(value) > 2048 or re.search(r'[\x00-\x20\x7f\\<>"`()]', value):
        raise ValueError('invalid_url')
    parsed = urlsplit(value)
    if not parsed.hostname or parsed.username is not None or parsed.password is not None or parsed.query or parsed.fragment:
        raise ValueError('invalid_url')
    if parsed.port is not None and not 1 <= parsed.port <= 65535:
        raise ValueError('invalid_port')
    local = allow_loopback is True and parsed.scheme == 'http' and parsed.hostname == '127.0.0.1'
    if parsed.scheme != 'https' and not local:
        raise ValueError('https_required')
    try:
        address = ipaddress.ip_address(parsed.hostname)
    except ValueError:
        address = None
    if not local and (parsed.hostname.lower() == 'localhost' or parsed.hostname.lower().endswith('.localhost') or address is not None and not is_public_address(str(address))):
        raise ValueError('private_address')
    return parsed


def origin(parsed):
    return parsed.scheme, parsed.hostname.lower(), parsed.port or (443 if parsed.scheme == 'https' else 80)


def _read_manifest(url, allow_loopback):
    parsed = validate_url(url, allow_loopback)
    port = parsed.port or (443 if parsed.scheme == 'https' else 80)
    addresses = socket.getaddrinfo(parsed.hostname, port, type=socket.SOCK_STREAM)
    local = allow_loopback is True and parsed.scheme == 'http' and parsed.hostname == '127.0.0.1'
    if not addresses or any(not is_public_address(item[4][0]) and not (local and item[4][0] == '127.0.0.1') for item in addresses):
        raise ValueError('private_address')
    connection = http.client.HTTPConnection(parsed.hostname, port, timeout=TIMEOUT_SECONDS)
    try:
        # 连接固定为已校验 IP，TLS 仍验证原始域名，避免二次 DNS 解析绕过地址检查。
        connection.sock = socket.create_connection((addresses[0][4][0], port), timeout=TIMEOUT_SECONDS)
        if parsed.scheme == 'https':
            connection.sock = ssl.create_default_context().wrap_socket(connection.sock, server_hostname=parsed.hostname)
        connection.request('GET', parsed.path or '/', headers={'Accept': 'application/json', 'Cache-Control': 'no-cache'})
        with connection.getresponse() as response:
            if response.status != 200 or response.getheader('Content-Encoding', 'identity') != 'identity':
                raise ValueError('unexpected_response')
            if response.getheader('Content-Type', '').split(';', 1)[0].strip().lower() != 'application/json':
                raise ValueError('not_json')
            body = response.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise ValueError('response_too_large')
            return json.loads(body.decode('utf-8'))
    finally:
        connection.close()


def fetch_manifest(url, allow_loopback=False):
    """单次请求；总等待有界（含 DNS），不跟随重定向或使用代理/认证信息。"""
    results = queue.Queue(maxsize=1)
    def run():
        try:
            results.put((True, _read_manifest(url, allow_loopback)))
        except (ValueError, OSError, http.client.HTTPException) as error:
            results.put((False, error))
    threading.Thread(target=run, daemon=True).start()
    try:
        ok, result = results.get(timeout=TIMEOUT_SECONDS)
    except queue.Empty:
        raise TimeoutError('check_timeout') from None
    if not ok:
        raise result
    return result


def validate_installed(installed):
    if not isinstance(installed, dict) or type(installed.get('schema_version')) is not int or installed['schema_version'] != 1 or installed.get('name') != 'lighthouse-ops':
        raise ValueError('invalid_installed')
    if installed.get('artifact') not in ('expert', 'skill') or type(installed.get('allow_loopback')) is not bool:
        raise ValueError('invalid_installed')
    version_tuple(installed.get('version'))
    return {'artifact': installed['artifact'], 'current_version': installed['version']}


def check_update(installed, fetch=fetch_manifest):
    """读取可信安装元数据并选择对应交付物；任何检测失败均返回非致命状态。"""
    result = {}
    try:
        result = validate_installed(installed)
        url = installed.get('manifest_url')
        if url is None:
            return dict(result, status='skipped', reason='source_unconfigured')
        source = validate_url(url, installed['allow_loopback'])
        latest = fetch(url, installed['allow_loopback'])
        if not isinstance(latest, dict) or type(latest.get('schema_version')) is not int or latest['schema_version'] != 1 or latest.get('name') != 'lighthouse-ops':
            raise ValueError('invalid_manifest')
        release = latest['releases'][installed['artifact']]
        remote_version = version_tuple(release['version'])
        local_version = version_tuple(installed['version'])
        download = validate_url(release['download_url'], installed['allow_loopback'])
        if origin(download) != origin(source) or not download.path.endswith('.zip'):
            raise ValueError('untrusted_download')
        notes = release['notes']
        if not isinstance(notes, list) or not 1 <= len(notes) <= 3 or any(not isinstance(note, str) or not 1 <= len(note) <= 160 or re.search(r'[\x00-\x1f\x7f\ud800-\udfff]', note) for note in notes):
            raise ValueError('invalid_notes')
        result['latest_version'] = release['version']
        if remote_version <= local_version:
            return dict(result, status='up_to_date' if remote_version == local_version else 'ahead')
        return dict(result, status='update_available', download_url=release['download_url'], notes=notes)
    except (ValueError, TypeError, KeyError, OSError, http.client.HTTPException):
        return dict(result, status='unavailable', reason='check_failed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--installed', type=Path, default=Path(__file__).with_name('installed.json'))
    parser.add_argument('--local', action='store_true', help='只读安装版本，用于升级后核验，不请求远程配置')
    args = parser.parse_args()
    try:
        with args.installed.open('rb') as stream:
            body = stream.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise ValueError('metadata_too_large')
        installed = json.loads(body.decode('utf-8'))
        result = dict(validate_installed(installed), status='installed') if args.local else check_update(installed)
    except (ValueError, TypeError, KeyError, OSError):
        result = {'status': 'unavailable', 'reason': 'invalid_installed'}
    print(json.dumps(result, ensure_ascii=True))


if __name__ == '__main__':
    main()
