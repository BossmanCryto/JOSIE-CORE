import hmac
import ipaddress


_ALLOWED_TARGET_NETWORKS = tuple(
    ipaddress.ip_network(network)
    for network in (
        "10.0.0.0/8",
        "172.16.0.0/12",
        "192.168.0.0/16",
        "100.64.0.0/10",
        "127.0.0.0/8",
    )
)


def parse_port(value):
    if not isinstance(value, str) or not value.isascii() or not value.isdigit():
        return None
    port = int(value)
    return port if 1 <= port <= 65535 else None


def is_allowed_target(value):
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return False
    return address.version == 4 and any(
        address in network for network in _ALLOWED_TARGET_NETWORKS
    )


def token_matches(expected, supplied):
    return bool(expected) and hmac.compare_digest(supplied, expected)
