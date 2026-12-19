"""2.1.15: HTTPS for the 3D models and pictures (engine/stage3d.py, engine/sgpics.py) on every system.

A Linux user (2026-12-19): "3D view is not available right now" for everything but the body sliders, and only some NPC
pictures. Our Linux and Mac programs carry their own OpenSSL, which looks for the system's certificates where the build
machine had them (Ubuntu's folders). On other Linux systems (and Macs) that folder is missing, so every check failed.
So: the first try uses the system's own list (as before, and what an antivirus web shield on Windows adds its root to);
when that check fails, the same request goes once more with the list shipped in the program (certifi, as Velocity does
since 2.1.4), and the way that worked is kept. Both check certificates; none is ever turned off."""
import ssl
import urllib.error

_KEPT = {}          # name -> index of the way that worked last (0: the system's list, 1: certifi)


def certifi_context():
    """An SSL context with certifi's list, or None when certifi is not there."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except (ImportError, OSError, ssl.SSLError):
        return None


def cert_failed(e):
    """True when e is a failed certificate check (not a missing host, a timeout or an HTTP error)."""
    if isinstance(e, urllib.error.HTTPError):
        return False
    r = getattr(e, 'reason', e)
    return isinstance(r, ssl.SSLCertVerificationError) or 'CERTIFICATE_VERIFY_FAILED' in str(r)


def open_with(name, openers, *a, **k):
    """openers[0](*a, **k), and when its certificate check fails, openers[1]; the one that worked is tried first next time."""
    order = sorted(range(len(openers)), key=lambda i: i != _KEPT.get(name, 0))
    last = None
    for i in order:
        try:
            r = openers[i](*a, **k)
            _KEPT[name] = i
            return r
        except Exception as e:                      # noqa: BLE001 - only a failed certificate check goes on to the next way
            if not cert_failed(e) or i == order[-1]:
                raise
            last = e
    raise last                                       # pragma: no cover
