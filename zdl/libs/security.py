"""Özet, imza, güvenli rastgelelik ve metin kodlama kütüphaneleri."""

from ..runtime import to_string

_ALGORITHMS = ("md5", "sha1", "sha256", "sha512", "sha3_256", "blake2b")


def _check(algorithm):
    if algorithm not in _ALGORITHMS:
        raise ValueError(f"unknown algorithm '{algorithm}' (use {', '.join(_ALGORITHMS)})")
    return algorithm


def hashing():  # Python: hashlib; sonuçlar onaltılık metindir
    import hashlib

    def function(name):
        return lambda text: hashlib.new(name, text.encode("utf-8")).hexdigest()

    def file(path, algorithm="sha256"):
        result = hashlib.new(_check(algorithm))
        with open(to_string(path), "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                result.update(block)
        return result.hexdigest()

    return {**{name: function(name) for name in _ALGORITHMS}, "file": file}


def signing():  # Python: hmac
    import hmac

    def sign(key, text, algorithm="sha256"):
        return hmac.new(key.encode("utf-8"), text.encode("utf-8"), _check(algorithm)).hexdigest()

    def verify(key, text, signature, algorithm="sha256"):
        """Süre ölçerek imza tahmin edilmesin diye sabit sürede karşılaştırır."""
        return hmac.compare_digest(sign(key, text, algorithm).encode("utf-8"),
                                   signature.encode("utf-8"))

    return {"sign": sign, "verify": verify}


def secrets():  # Python: secrets; `random`dan farkı tahmin edilememesidir
    import secrets as sc
    import string

    def password(length=16):
        if length < 1:
            raise ValueError("password length must be at least 1")
        return "".join(sc.choice(string.ascii_letters + string.digits + "!#$%&*+-=?@_")
                       for _ in range(length))

    return {
        "token": lambda size=32: sc.token_hex(size),
        "url_token": lambda size=32: sc.token_urlsafe(size),
        "number": lambda limit: sc.randbelow(limit),
        "choice": lambda items: sc.choice(items), "password": password,
        "equal": lambda a, b: sc.compare_digest(a.encode("utf-8"), b.encode("utf-8")),
    }


def encoding():  # Python: base64
    import base64

    def from_base64(text, url_safe=False):
        text += "=" * (-len(text) % 4)  # adreslerde sondaki `=` çoğunlukla atılır
        return base64.b64decode(text, b"-_" if url_safe else None, validate=True).decode("utf-8")

    return {
        "to_base64": lambda text, url_safe=False: base64.b64encode(
            text.encode("utf-8"), b"-_" if url_safe else None).decode("ascii"),
        "from_base64": from_base64,
        "to_base32": lambda text: base64.b32encode(text.encode("utf-8")).decode("ascii"),
        "from_base32": lambda text: base64.b32decode(text).decode("utf-8"),
        "to_hex": lambda text: text.encode("utf-8").hex(),
        "from_hex": lambda text: bytes.fromhex(text).decode("utf-8"),
    }
