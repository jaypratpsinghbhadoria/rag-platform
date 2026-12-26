
from __future__ import annotations
import ipaddress
import socket
from urllib.parse import urlparse

ALLOWED_SCHEMES = {'http', 'https'}
BLOCKED_HOSTNAMES = {'localhost', '127.0.0.1', '0.0.0.0', '::1', 'metadata.google.internal'}


def _is_private_ip(ip: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip)
        return (
            addr.is_private or addr.is_loopback or addr.is_link_local or
            addr.is_reserved or addr.is_multicast or addr.is_unspecified
        )
    except ValueError:
        return True


def validate_url(url: str) -> str:
    parsed = urlparse((url or '').strip())
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise ValueError(f'Unsupported URL scheme: {parsed.scheme}')
    hostname = (parsed.hostname or '').lower().strip('.')
    if not hostname:
        raise ValueError('URL must include a hostname')
    if hostname in BLOCKED_HOSTNAMES or hostname.endswith('.local') or hostname.endswith('.internal'):
        raise ValueError('Access to local/internal hosts is not allowed')
    # resolve DNS
    try:
        infos = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == 'https' else 80))
    except socket.gaierror as e:
        raise ValueError(f'Could not resolve hostname: {hostname}') from e
    for info in infos:
        ip = info[4][0]
        if _is_private_ip(ip):
            raise ValueError(f'Access to private/resolved internal IP is not allowed: {ip}')
    return parsed.geturl()


def is_safe_redirect(original_url: str, redirect_url: str) -> bool:
    try:
        # resolve relative redirects
        from urllib.parse import urljoin
        target = urljoin(original_url, redirect_url)
        validate_url(target)
        return True
    except Exception:
        return False
