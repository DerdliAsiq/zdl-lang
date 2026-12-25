"""`import` ile alınan yerleşik kütüphaneler; her biri ilk kullanıldığında yüklenir.

Her kütüphane, grubunun dosyasındaki aynı adlı fonksiyondur ve {ad: değer} döner.
Python nesneleri ZDL'ye doğrudan verilmez: `Native` sınıflarıyla sarılır."""

from importlib import import_module
from types import FunctionType

from ..runtime import Module, ZdlObject

_GROUPS = {
    "text": ("regex", "letters", "paragraph", "compare", "unicode"),
    "times": ("dates", "timezones", "calendar"),
    "data": ("containers", "priority", "binsearch", "sequences", "functions", "operators"),
    "files": ("paths", "folders", "finder", "tempfiles", "textbuffer", "csv", "ini", "toml",
              "xml", "gzip", "compression", "ziparchive", "tararchive"),
    "numbers": ("stats", "decimals", "fractions", "complex"),
    "security": ("hashing", "signing", "secrets", "encoding"),
    "system": ("commands", "computer", "options", "logs", "password", "pretty", "colors",
               "stopwatch", "web"),
    "gui": ("gui",),
}
LIBRARIES = {name: group for group, names in _GROUPS.items() for name in names}
_loaded = {}


def load(name):
    if name not in _loaded:
        members = getattr(import_module(f"{__name__}.{LIBRARIES[name]}"), name)()
        for key, value in members.items():
            if isinstance(value, FunctionType):  # hata mesajında ve çıktıda ZDL adı görünsün
                value.__name__ = value.__qualname__ = key
        _loaded[name] = Module(name, members)
    return _loaded[name]


class Native(ZdlObject):
    """Python nesnesi saran ZDL sınıfı. Alt sınıflar `__str__` yazar; `_` ile başlayanlar içseldir."""

    def __repr__(self):
        return str(self)

    def __str__(self):
        return f"<{type(self).__name__}>"
