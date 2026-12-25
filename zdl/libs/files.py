"""Dosya, veri biçimi ve arşiv kütüphaneleri. Dosyalar UTF-8 metindir; ZDL'de bayt türü yoktur."""

import io
import os
import pathlib

from ..runtime import to_string
from ..stdlib import ZdlFile
from . import Native


def _read(path):
    # utf-8-sig: Excel ve Not Defteri'nin dosya başına koyduğu işareti atar
    with open(to_string(path), encoding="utf-8-sig", newline="") as f:
        return f.read()


def _write(path, text):
    with open(to_string(path), "w", encoding="utf-8", newline="") as f:
        f.write(text)


def _path_list(paths):
    """Tek yol veya yol listesi."""
    return [to_string(p) for p in (paths if isinstance(paths, (list, tuple)) else [paths])]


class Path(Native):
    """Dosya veya klasör yolu: `paths.Path("a") / "b.txt"`"""

    def __init__(self, *parts):
        self._v = pathlib.Path(*(
            p if isinstance(p, pathlib.Path) else to_string(p) for p in parts))

    name = property(lambda self: self._v.name)
    stem = property(lambda self: self._v.stem)
    suffix = property(lambda self: self._v.suffix)
    parent = property(lambda self: Path(self._v.parent))
    parts = property(lambda self: list(self._v.parts))

    def exists(self):
        return self._v.exists()

    def is_file(self):
        return self._v.is_file()

    def is_dir(self):
        return self._v.is_dir()

    def size(self):
        return self._v.stat().st_size

    def absolute(self):
        return Path(self._v.resolve())

    def join(self, *parts):
        return Path(self._v, *parts)

    def with_name(self, name):
        return Path(self._v.with_name(name))

    def with_suffix(self, suffix):
        return Path(self._v.with_suffix(suffix))

    def read(self):
        return self._v.read_text(encoding="utf-8")

    def write(self, text):
        self._v.write_text(to_string(text), encoding="utf-8")

    def append(self, text):
        with self._v.open("a", encoding="utf-8") as f:
            f.write(to_string(text))

    def make_dir(self):
        """Eksik üst klasörleri de oluşturur; klasör varsa hata vermez."""
        self._v.mkdir(parents=True, exist_ok=True)

    def list(self):
        return [Path(p) for p in sorted(self._v.iterdir())]

    def find(self, pattern):
        """Alt klasörlerde de arar: `find("*.zd")`"""
        return [Path(p) for p in sorted(self._v.rglob(pattern))]

    def rename(self, target):
        return Path(self._v.rename(to_string(target)))

    def delete(self):
        """Dosyayı veya boş klasörü siler."""
        if self._v.is_dir() and not self._v.is_symlink():
            self._v.rmdir()
        else:
            self._v.unlink()

    def __truediv__(self, part):
        return Path(self._v, part)

    def __eq__(self, other):
        return self._v == other._v if isinstance(other, Path) else NotImplemented

    def __lt__(self, other):
        return self._v < other._v if isinstance(other, Path) else NotImplemented

    def __hash__(self):
        return hash(self._v)

    def __str__(self):
        return str(self._v)


def paths():  # Python: pathlib
    return {"Path": Path, "current": lambda: Path(pathlib.Path.cwd()),
            "home": lambda: Path(pathlib.Path.home())}


def folders():  # Python: shutil
    import shutil

    def copy(source, target):
        """Dosyayı veya klasörü (içindekilerle) kopyalar; yeni yolu döner."""
        source, target = to_string(source), to_string(target)
        return (shutil.copytree if os.path.isdir(source) else shutil.copy2)(source, target)

    def disk_space(path="."):
        usage = shutil.disk_usage(to_string(path))
        return {"total": usage.total, "used": usage.used, "free": usage.free}

    return {
        "copy": copy, "disk_space": disk_space,
        "move": lambda source, target: shutil.move(to_string(source), to_string(target)),
        "delete_all": lambda path: shutil.rmtree(to_string(path)),
        "find_program": lambda name: shutil.which(name),
    }


def finder():  # Python: glob, fnmatch
    import fnmatch
    import glob

    def find(pattern, folder=None):
        """`**` alt klasörlere de bakar: `find("**/*.zd")`"""
        folder = None if folder is None else to_string(folder)
        found = glob.glob(to_string(pattern), root_dir=folder, recursive=True)
        return sorted(os.path.join(folder, p) if folder else p for p in found)

    return {"find": find, "matches": lambda name, pattern: fnmatch.fnmatch(
        to_string(name), pattern)}


class TempFolder(Native):
    """`with tempfiles.TempFolder() as yol:` — blok bitince içindekilerle silinir."""

    def __init__(self):
        import tempfile
        self._v = tempfile.TemporaryDirectory(prefix="zdl-")

    def __enter__(self):
        return self._v.name

    def __exit__(self, error, message):
        self._v.cleanup()


def tempfiles():  # Python: tempfile
    import tempfile

    def file(suffix=""):
        handle, path = tempfile.mkstemp(suffix, "zdl-")
        os.close(handle)
        return path

    return {"file": file, "folder": lambda: tempfile.mkdtemp(prefix="zdl-"),
            "TempFolder": TempFolder}


class TextBuffer(ZdlFile):
    """Bellekteki dosya: `open()` nesnesi gibi okunur ve yazılır."""

    def text(self):
        return self._open("text").getvalue()

    def rewind(self):
        self._open("rewind").seek(0)


def textbuffer():  # Python: io
    return {"create": lambda text="": TextBuffer(io.StringIO(text))}


def csv():  # Python: csv
    import csv as _csv

    def parse(text, separator=","):
        return list(_csv.reader(io.StringIO(text, newline=""), delimiter=separator))

    def parse_dicts(text, separator=","):
        rows = [row for row in parse(text, separator) if row]
        for number, row in enumerate(rows, 1):
            if len(row) != len(rows[0]):
                raise ValueError(f"row {number} has {len(row)} columns, expected {len(rows[0])}")
        return [dict(zip(rows[0], row)) for row in rows[1:]]

    def stringify(rows, separator=","):
        """Satırlar liste veya sözlüktür; sözlükte başlık satırı da yazılır."""
        rows, out = list(rows), io.StringIO(newline="")
        writer = _csv.writer(out, delimiter=separator, lineterminator="\n")
        if rows and isinstance(rows[0], dict):
            header = list(rows[0])
            for number, row in enumerate(rows, 1):
                if set(row) != set(header):
                    raise ValueError(f"row {number} does not have the same keys as row 1")
            rows = [header] + [[row[key] for key in header] for row in rows]
        writer.writerows([["" if v is None else to_string(v) for v in row] for row in rows])
        return out.getvalue()

    return {
        "parse": parse, "parse_dicts": parse_dicts, "stringify": stringify,
        "read": lambda path, separator=",": parse(_read(path), separator),
        "read_dicts": lambda path, separator=",": parse_dicts(_read(path), separator),
        "write": lambda path, rows, separator=",": _write(path, stringify(rows, separator)),
    }


def ini():  # Python: configparser
    import configparser

    def parser():
        result = configparser.ConfigParser(interpolation=None)
        result.optionxform = str  # anahtarların büyük/küçük harfi korunur
        return result

    def parse(text):
        config = parser()
        config.read_string(text)
        return {name: dict(config[name]) for name in config.sections()}

    def stringify(data):
        config, out = parser(), io.StringIO()
        config.read_dict({name: {to_string(k): to_string(v) for k, v in section.items()}
                          for name, section in data.items()})
        config.write(out)
        return out.getvalue()

    return {"parse": parse, "stringify": stringify, "read": lambda path: parse(_read(path)),
            "write": lambda path, data: _write(path, stringify(data))}


def toml():  # Python: tomllib (3.10'da yok; toml_lite o zaman TOML'un bir kısmını okur)
    from .. import toml_lite
    from .times import from_python

    def parse(text):
        return from_python(toml_lite.loads(text))

    return {"parse": parse,
            "stringify": lambda data: toml_lite.dumps(data),
            "read": lambda path: parse(_read(path)),
            "write": lambda path, data: _write(path, toml_lite.dumps(data))}


class Element(Native):
    """XML öğesi. `tail`, öğe kapandıktan sonra gelen metindir."""

    def __init__(self, tag, attributes=None, text="", children=None):
        self.tag = tag
        self.attributes = dict(attributes or {})
        self.text = text
        self.children = list(children or [])
        self.tail = ""

    def find_all(self, tag):
        """Bütün alt öğelerde arar."""
        found = []
        for child in self.children:
            found += [child] * (child.tag == tag) + child.find_all(tag)
        return found

    def find(self, tag):
        return next(iter(self.find_all(tag)), None)

    def add(self, child):
        if not isinstance(child, Element):
            raise TypeError("add() needs an xml.Element")
        self.children.append(child)
        return child

    def __str__(self):
        return f"<{self.tag}>"


def xml():  # Python: xml.etree
    import xml.etree.ElementTree as tree

    def wrap(node):
        element = Element(node.tag, node.attrib, node.text or "", map(wrap, node))
        element.tail = node.tail or ""
        return element

    def unwrap(element):
        node = tree.Element(to_string(element.tag),
                            {to_string(k): to_string(v) for k, v in element.attributes.items()})
        node.text, node.tail = to_string(element.text), to_string(element.tail)
        node.extend(map(unwrap, element.children))
        return node

    def parse(text):
        return wrap(tree.fromstring(text))

    def stringify(element):
        return tree.tostring(unwrap(element), encoding="unicode")

    def read(path):
        with open(to_string(path), "rb") as f:  # kodlamayı XML başlığı belirler
            return wrap(tree.fromstring(f.read()))

    return {"Element": Element, "parse": parse, "stringify": stringify, "read": read,
            "write": lambda path, element: _write(path, stringify(element))}


def gzip():  # Python: gzip
    import gzip as gz
    import shutil

    def read(path):
        with gz.open(to_string(path), "rt", encoding="utf-8") as f:
            return f.read()

    def write(path, text):
        with gz.open(to_string(path), "wt", encoding="utf-8") as f:
            f.write(to_string(text))

    def transfer(source, target, open_source, open_target):
        with open_source(to_string(source), "rb") as a, open_target(to_string(target), "wb") as b:
            shutil.copyfileobj(a, b)

    return {"read": read, "write": write,
            "pack": lambda source, target: transfer(source, target, open, gz.open),
            "unpack": lambda source, target: transfer(source, target, gz.open, open)}


def compression():  # Python: zlib; sıkışmış veri base64 metnidir
    import base64
    import zlib
    return {
        "compress": lambda text, level=6: base64.b64encode(
            zlib.compress(text.encode("utf-8"), level)).decode("ascii"),
        "decompress": lambda data: zlib.decompress(
            base64.b64decode(data, validate=True)).decode("utf-8"),
        "crc32": lambda text: zlib.crc32(text.encode("utf-8")),
    }


def _archive_files(archive, paths):
    """[(dosya, arşivdeki adı)]; klasörler içindekilerle eklenir."""
    archive, found = os.path.abspath(archive), []
    for path in _path_list(paths):
        base = os.path.dirname(os.path.abspath(path))
        if not os.path.isdir(path):
            found.append((path, os.path.basename(path)))
        for root, dirs, names in os.walk(path):
            dirs.sort()
            for name in [""] + sorted(names):
                full = os.path.join(root, name) if name else root
                if os.path.abspath(full) != archive:  # arşiv kendini içermesin
                    found.append((full, os.path.relpath(os.path.abspath(full), base)))
    return found


def ziparchive():  # Python: zipfile
    import zipfile

    def put(archive, paths, mode):
        archive = to_string(archive)
        files = _archive_files(archive, paths)
        with zipfile.ZipFile(archive, mode, zipfile.ZIP_DEFLATED) as z:
            for full, name in files:
                z.write(full, name)

    def names(archive):
        with zipfile.ZipFile(to_string(archive)) as z:
            return z.namelist()

    def read(archive, name):
        with zipfile.ZipFile(to_string(archive)) as z:
            return z.read(name).decode("utf-8")

    def extract(archive, folder="."):
        with zipfile.ZipFile(to_string(archive)) as z:
            z.extractall(to_string(folder))

    return {"create": lambda archive, paths: put(archive, paths, "w"),
            "add": lambda archive, paths: put(archive, paths, "a"),
            "names": names, "read": read, "extract": extract}


def tararchive():  # Python: tarfile
    import tarfile

    def create(archive, paths):
        """Uzantı `.gz`, `.bz2` veya `.xz` ise sıkıştırır."""
        archive = to_string(archive)
        kind = {".gz": "gz", ".tgz": "gz", ".bz2": "bz2", ".xz": "xz"}.get(
            os.path.splitext(archive)[1], "")
        files = _archive_files(archive, paths)
        with tarfile.open(archive, f"w:{kind}") as t:
            for full, name in files:
                t.add(full, name, recursive=False)

    def names(archive):
        with tarfile.open(to_string(archive)) as t:
            return t.getnames()

    def read(archive, name):
        with tarfile.open(to_string(archive)) as t:
            member = t.extractfile(name)
            if member is None:
                raise ValueError(f"'{name}' is not a file")
            return member.read().decode("utf-8")

    def extract(archive, folder="."):
        target = os.path.abspath(to_string(folder))
        with tarfile.open(to_string(archive)) as t:
            if hasattr(tarfile, "data_filter"):
                t.extractall(target, filter="data")
                return
            # 3.10'un eski yamalarında `filter` yok: klasör dışına yazmayı kendimiz engelleriz
            import shutil
            for member in t.getmembers():
                path = os.path.abspath(os.path.join(target, member.name))
                if (member.islnk() or member.issym() or member.isdev()
                        or os.path.commonpath([target, path]) != target):
                    raise OSError(f"unsafe tar member: {member.name}")
                if member.isdir():
                    os.makedirs(path, exist_ok=True)
                elif member.isfile():
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    source = t.extractfile(member)
                    with open(path, "wb") as out:
                        shutil.copyfileobj(source, out)

    return {"create": create, "names": names, "read": read, "extract": extract}
