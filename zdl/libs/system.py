"""Sistem, komut satırı, çıktı ve web kütüphaneleri."""

import os
import sys
import time

from .. import __version__
from ..runtime import BuiltinType, literal, to_string
from . import Native


class Result(Native):
    """Biten komutun sonucu."""

    def __init__(self, code, output, errors):
        self.code = code
        self.output = output
        self.errors = errors
        self.ok = code == 0

    def __str__(self):
        return f"<Result code={self.code}>"


def commands():  # Python: subprocess
    import subprocess

    def execute(command, shell, input, folder, timeout):
        try:
            done = subprocess.run(
                command, shell=shell, capture_output=True, encoding="utf-8", errors="replace",
                cwd=None if folder is None else to_string(folder), timeout=timeout,
                **({"stdin": subprocess.DEVNULL} if input is None else {"input": input}))
        except subprocess.TimeoutExpired:
            raise OSError(f"command timed out after {timeout} seconds") from None
        return Result(done.returncode, done.stdout, done.stderr)

    def run(command, input=None, folder=None, timeout=None):
        """`run(["git", "status"])`: kabuk kullanılmaz, argümanlar olduğu gibi gider."""
        if not isinstance(command, (list, tuple)) or not command:
            raise TypeError('run() needs a list like ["git", "status"]; use shell() for text')
        return execute([to_string(part) for part in command], False, input, folder, timeout)

    def shell(command, input=None, folder=None, timeout=None):
        """Metni sistem kabuğunda çalıştırır; içine kullanıcı girdisi koyma."""
        if not isinstance(command, str):
            raise TypeError("shell() needs a string; use run() for a list")
        return execute(command, True, input, folder, timeout)

    return {"run": run, "shell": shell, "Result": Result}


def computer():  # Python: platform
    import platform
    return {"system": platform.system(), "release": platform.release(),
            "version": platform.version(), "machine": platform.machine(),
            "name": platform.node(), "description": platform.platform(),
            "cpu_count": os.cpu_count()}


class Options(Native):
    """Komut satırı seçenekleri: `Options("açıklama").flag("verbose").parse(sys.argv[1:])`"""

    def __init__(self, description="", program=None):
        import argparse
        self._v = argparse.ArgumentParser(prog=program or "program", description=description)

    def _add(self, *names, kind=None, **settings):
        if kind is not None:
            def convert(text):
                return kind(text)
            convert.__name__ = kind.name if isinstance(kind, BuiltinType) else "value"
            settings["type"] = convert
        # argparse yardım metnindeki `%` işaretini biçim sayar
        settings["help"] = settings["help"].replace("%", "%%")
        self._v.add_argument(*names, **settings)
        return self

    def argument(self, name, help="", kind=None, many=False):
        """Zorunlu, sıralı argüman; `many` ise en az bir tane, liste olarak."""
        return self._add(name, help=help, kind=kind, **({"nargs": "+"} if many else {}))

    def option(self, name, help="", default=None, kind=None, short=None):
        """`--ad değer`"""
        return self._add(*self._names(name, short), help=help, kind=kind, default=default)

    def flag(self, name, help="", short=None):
        """`--ad`: verilirse true"""
        return self._add(*self._names(name, short), help=help, action="store_true")

    @staticmethod
    def _names(name, short):
        return ([f"-{short}"] if short else []) + [f"--{name}"]

    def parse(self, arguments):
        """Sözlük döner. Hatalı kullanımda ve `--help`te mesaj yazıp programı bitirir."""
        return vars(self._v.parse_args([to_string(a) for a in arguments]))


def options():  # Python: argparse
    return {"Options": Options}


def logs():  # Python: logging
    import logging

    class Screen(logging.StreamHandler):
        """Her kayıtta o anki hata akışına yazar."""

        @property
        def stream(self):
            return sys.stderr

        @stream.setter
        def stream(self, value):
            pass

    logger = logging.getLogger("zdl")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    style = logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%Y-%m-%d %H:%M:%S")
    names = ("debug", "info", "warning", "error", "critical")

    def attach(handler):
        handler.setFormatter(style)
        logger.addHandler(handler)

    def function(name):
        number = getattr(logging, name.upper())
        return lambda *parts: logger.log(number, "%s", " ".join(map(to_string, parts)))

    def set_level(name):
        if name not in names:
            raise ValueError(f"unknown log level '{name}' (use {', '.join(names)})")
        logger.setLevel(name.upper())

    def to_file(path):
        """Kayıtları ekrana ek olarak dosyanın sonuna da yazar."""
        attach(logging.FileHandler(to_string(path), encoding="utf-8"))

    attach(Screen())
    return {**{name: function(name) for name in names}, "set_level": set_level,
            "to_file": to_file}


def password():  # Python: getpass
    import getpass
    return {"ask": lambda prompt="Password: ": getpass.getpass(to_string(prompt)),
            "user_name": lambda: getpass.getuser()}


def pretty():  # Python: pprint
    def lines(value, width, indent, parents):
        """Satıra sığmayan liste ve sözlükleri öğe öğe alt satırlara böler."""
        text = literal(value, parents)
        if len(text) + indent <= width or not value or id(value) in parents \
                or not isinstance(value, (list, tuple, dict)):
            return text
        parents += (id(value),)
        inner, space = indent + 4, " " * (indent + 4)
        if isinstance(value, dict):
            parts = [f"{literal(k)}: {lines(v, width, inner, parents)}" for k, v in value.items()]
        else:
            parts = [lines(v, width, inner, parents) for v in value]
        start, end = {list: "[]", tuple: "()", dict: "{}"}[type(value)]
        body = "".join(f"{space}{part},\n" for part in parts)
        return f"{start}\n{body}{' ' * indent}{end}"

    def format(value, width=80):
        return lines(value, width, 0, ())

    def show(value, width=80):
        print(format(value, width))

    return {"format": format, "show": show}


def colors():  # Python: colorama yerine ANSI renk kodları
    import re
    names = ("black", "red", "green", "yellow", "blue", "magenta", "cyan", "white")
    styles = {"bold": 1, "dim": 2, "italic": 3, "underline": 4, "reverse": 7}
    state = {"enabled": None}  # None: terminale yazılıyorsa açık
    if os.name == "nt":
        os.system("")  # eski Windows konsolunda ANSI kodlarını açar

    def paint(text, code):
        enabled = state["enabled"]
        if enabled is None:
            enabled = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
        text = to_string(text)
        return f"\033[{code}m{text}\033[0m" if enabled else text

    def function(code):
        return lambda text: paint(text, code)

    def enable(on=True):
        """Rengi zorla açar veya kapatır (dosyaya yazarken kendiliğinden kapalıdır)."""
        state["enabled"] = bool(on)

    return {**{name: function(30 + i) for i, name in enumerate(names)},
            **{f"on_{name}": function(40 + i) for i, name in enumerate(names)},
            **{name: function(code) for name, code in styles.items()},
            "enable": enable, "remove": lambda text: re.sub(r"\033\[[0-9;]*m", "", text)}


class Stopwatch(Native):
    """Oluşturulduğu anda çalışmaya başlar."""

    def __init__(self):
        self.restart()

    def restart(self):
        self._v = time.perf_counter()

    def elapsed(self):
        return time.perf_counter() - self._v

    def __str__(self):
        return f"{self.elapsed():.3f} s"


def stopwatch():  # Python: timeit
    def measure(fn, times=1):
        """`fn()` çağrısının ortalama süresi (saniye)."""
        if times < 1:
            raise ValueError("times must be at least 1")
        start = time.perf_counter()
        for _ in range(times):
            fn()
        return (time.perf_counter() - start) / times

    return {"Stopwatch": Stopwatch, "measure": measure}


class Response(Native):
    """Web yanıtı; 404 gibi hata kodları da yanıttır, `ok` false olur."""

    def __init__(self, status, headers, text, url):
        self.status = status
        self.headers = headers
        self.text = text
        self.url = url
        self.ok = 200 <= status < 300

    def json(self):
        import json
        return json.loads(self.text)

    def __str__(self):
        return f"<Response {self.status}>"


def web():  # Python: urllib
    import urllib.error
    import urllib.parse
    import urllib.request

    from ..stdlib import _json_stringify

    def open_url(url, data, headers, timeout, method=None):
        if not url.lower().startswith(("http://", "https://")):  # file:// yerel dosya okurdu
            raise ValueError(f"web address must start with http:// or https://: '{url}'")
        given = {to_string(k): to_string(v) for k, v in (headers or {}).items()}
        request = urllib.request.Request(
            url, data, {"User-Agent": f"zdl/{__version__}", **given}, method=method)
        try:
            return urllib.request.urlopen(request, timeout=timeout)
        except urllib.error.HTTPError as e:
            return e

    def request(url, data, headers, timeout, method=None):
        with open_url(url, data, headers, timeout, method) as reply:
            body = reply.read()
            try:
                text = body.decode(reply.headers.get_content_charset() or "utf-8", "replace")
            except LookupError:  # sunucu bilinmeyen kodlama adı göndermiş
                text = body.decode("utf-8", "replace")
            return Response(reply.status, {k.lower(): v for k, v in reply.headers.items()},
                            text, reply.url)

    def get(url, headers=None, timeout=20):
        return request(url, None, headers, timeout)

    def post(url, data=None, json=None, headers=None, timeout=20):
        """`json` JSON olarak, sözlük `data` form olarak, metin `data` olduğu gibi gider."""
        headers = dict(headers or {})
        if json is not None:
            data = _json_stringify(json)
            headers.setdefault("Content-Type", "application/json")
        elif isinstance(data, dict):
            data = query(data)
        return request(url, to_string("" if data is None else data).encode("utf-8"), headers,
                       timeout, "POST")

    def download(url, path, timeout=20):
        """Dosyayı olduğu gibi (baytlarıyla) kaydeder."""
        import shutil
        with open_url(url, None, None, timeout) as reply:
            if not 200 <= reply.status < 300:
                raise OSError(f"download failed ({url}): HTTP {reply.status}")
            with open(to_string(path), "wb") as f:
                shutil.copyfileobj(reply, f)

    def query(values):
        return urllib.parse.urlencode({to_string(k): to_string(v) for k, v in values.items()})

    def parse(url):
        parts = urllib.parse.urlsplit(url)
        return {"scheme": parts.scheme, "host": parts.hostname, "port": parts.port,
                "path": parts.path, "query": dict(urllib.parse.parse_qsl(
                    parts.query, keep_blank_values=True)), "fragment": parts.fragment}

    return {"get": get, "post": post, "download": download, "query": query, "parse": parse,
            "join": lambda base, url: urllib.parse.urljoin(base, url),
            "encode": lambda text: urllib.parse.quote(to_string(text), safe=""),
            "decode": lambda text: urllib.parse.unquote(text), "Response": Response}
