"""URL syntax for browser-observed streams. No provider registry."""
import ipaddress
import re
from urllib.parse import urlsplit


def web_url(value):
    if not isinstance(value, str) or len(value) > 8192 or re.search(r'[\x00-\x20\\]', value):
        return False
    try:
        u = urlsplit(value)
        host = (u.hostname or '').rstrip('.').lower()
        if (u.scheme not in ('http', 'https') or u.username is not None or u.password is not None
                or u.port not in (None, 80, 443) or not host):
            return False
        try:
            ip = ipaddress.ip_address(host)
            return ip.is_global and not ip.is_multicast
        except ValueError:
            return '.' in host and host.rsplit('.', 1)[-1].isalpha() and not host.endswith(('.local', '.localhost', '.internal'))
    except ValueError:
        return False


def browser_page(value):
    return web_url(value) and not urlsplit(value).path.lower().endswith('.flv')

def redirected_page(original, final, redirects, frame):
    """Follow only document redirects reported for the navigation's own frame."""
    page = original.split('#', 1)[0]
    for _ in range(10):
        if page == final.split('#', 1)[0]:
            return True
        page = redirects.get((frame, page))
        if not page:
            break
    return False
