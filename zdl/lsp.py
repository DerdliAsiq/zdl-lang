"""`zdl lsp`: stdio üzerinden JSON-RPC 2.0 ile dil sunucusu (yalnızca standart kütüphane)."""

import json
import re
import sys
import traceback

from . import __version__
from .checker import analyze
from .errors import ZdlSyntaxError
from .formatter import format_source
from . import libs
from .runtime import Module
from .tokens import KEYWORDS

# LSP CompletionItemKind
_KINDS = {"fn": 3, "class": 7, "import": 9, "from": 9, "let": 21}
_VARIABLE, _FUNCTION, _MODULE, _KEYWORD = 6, 3, 9, 14


def _utf16(text):
    """LSP sütunları UTF-16 birimiyle sayılır."""
    return len(text.encode("utf-16-le")) // 2


class Document:
    def __init__(self, uri, text):
        self.uri = uri
        self.analysis = None  # sözdizimi bozukken son geçerli analiz kalır
        self.update(text)

    def update(self, text):
        self.text = text
        self.lines = text.replace("\r\n", "\n").split("\n")
        analysis, self.errors = analyze("\n".join(self.lines), self.uri)
        self.analysis = analysis or self.analysis

    def column(self, position):
        """LSP konumunu (satır metni, kod noktası indeksi) çiftine çevirir."""
        if position["line"] >= len(self.lines):
            return "", 0
        text = self.lines[position["line"]]
        units = text.encode("utf-16-le")[: position["character"] * 2]
        return text, len(units.decode("utf-16-le", "ignore"))

    def range(self, line, col, length):
        text = self.lines[line - 1] if 0 < line <= len(self.lines) else ""
        start = _utf16(text[: col - 1])
        return {"start": {"line": line - 1, "character": start},
                "end": {"line": line - 1,
                        "character": start + _utf16(text[col - 1: col - 1 + length])}}

    def name_at(self, position):
        """İmlecin altındaki ismin (satır, sütun, isim, Symbol | None) kaydı."""
        if self.analysis is None:
            return None
        text, index = self.column(position)
        for item in self.analysis.names:
            line, col, name, _ = item
            if (line == position["line"] + 1 and col - 1 <= index <= col - 1 + len(name)
                    and text.startswith(name, col - 1)):
                return item
        return None

    def visible(self, position):
        """İmleçten görünen semboller; içteki kapsam dıştakini gölgeler."""
        if self.analysis is None:
            return {}
        text, index = self.column(position)
        line = position["line"] + 1
        indent = min(index, len(text) - len(text.lstrip(" ")))
        found = {}
        for scope in self.analysis.scopes:  # dıştan içe sıralı
            # end + 1: analizden sonra blok sonuna eklenmiş satır
            if scope.start <= line <= scope.end + 1 and indent >= scope.indent:
                found.update(scope.symbols)
        return found


class Server:
    def __init__(self, reader, writer):
        self.reader = reader
        self.writer = writer
        self.documents = {}
        self.shutdown = False
        self.requests = {
            "initialize": self.initialize,
            "shutdown": self.on_shutdown,
            "textDocument/completion": self.completion,
            "textDocument/definition": self.definition,
            "textDocument/hover": self.hover,
            "textDocument/formatting": self.formatting,
        }
        self.notifications = {
            "textDocument/didOpen": self.did_open,
            "textDocument/didChange": self.did_change,
            "textDocument/didClose": self.did_close,
        }

    # ---------- taşıma ----------

    def read(self):
        length = None
        while True:
            line = self.reader.readline()
            if not line:
                return None
            if not line.strip():
                if length is None:
                    continue
                body = self.reader.read(length)
                return body if len(body) == length else None
            name, _, value = line.partition(b":")
            if name.strip().lower() == b"content-length":
                length = int(value)

    def send(self, **message):
        body = json.dumps({"jsonrpc": "2.0", **message}, ensure_ascii=False).encode("utf-8")
        self.writer.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
        self.writer.flush()

    def run(self):
        """`exit` veya akış sonuna kadar çalışır; çıkış kodunu döner."""
        while True:
            body = self.read()
            if body is None:
                return 1
            try:
                message = json.loads(body.decode("utf-8"))
            except ValueError:
                self.send(id=None, error={"code": -32700, "message": "Parse error"})
                continue
            if message.get("method") == "exit":
                return 0 if self.shutdown else 1
            self.handle(message)

    def handle(self, message):
        method, params = message.get("method"), message.get("params") or {}
        try:
            if "id" not in message:
                if method in self.notifications:
                    self.notifications[method](params)
            elif method in self.requests:
                self.send(id=message["id"], result=self.requests[method](params))
            elif method is not None:
                self.send(id=message["id"], error={
                    "code": -32601, "message": f"Method not found: {method}"})
        except Exception as e:  # tek hatalı istek sunucuyu düşürmemeli
            traceback.print_exc(file=sys.stderr)
            if "id" in message:
                self.send(id=message["id"], error={
                    "code": -32603, "message": f"{type(e).__name__}: {e}"})

    # ---------- yaşam döngüsü ve belgeler ----------

    def initialize(self, params):
        return {
            "capabilities": {
                "textDocumentSync": 1,  # her değişiklikte tam metin
                "completionProvider": {"triggerCharacters": ["."]},
                "definitionProvider": True,
                "hoverProvider": True,
                "documentFormattingProvider": True,
            },
            "serverInfo": {"name": "zdl", "version": __version__},
        }

    def on_shutdown(self, params):
        self.shutdown = True

    def did_open(self, params):
        doc = params["textDocument"]
        self.documents[doc["uri"]] = Document(doc["uri"], doc["text"])
        self.publish(doc["uri"])

    def did_change(self, params):
        uri = params["textDocument"]["uri"]
        self.documents[uri].update(params["contentChanges"][-1]["text"])
        self.publish(uri)

    def did_close(self, params):
        uri = params["textDocument"]["uri"]
        self.documents.pop(uri, None)
        self.send(method="textDocument/publishDiagnostics",
                  params={"uri": uri, "diagnostics": []})

    def publish(self, uri):
        doc = self.documents[uri]
        diagnostics = []
        for error in doc.errors:
            line, col = error.line or 1, error.col or 1
            text = doc.lines[line - 1] if line <= len(doc.lines) else ""
            word = re.compile(r"\w+").match(text, col - 1)
            message = re.sub(r"^SyntaxError: | \(line \d+, col \d+\)$", "", error.msg)
            if error.hint:
                message += f"\n{error.hint}"
            diagnostics.append({
                "range": doc.range(line, col, len(word.group()) if word else 1),
                "severity": 1, "source": "zdl", "message": message})
        self.send(method="textDocument/publishDiagnostics",
                  params={"uri": uri, "diagnostics": diagnostics})

    # ---------- istekler ----------

    def _document(self, params):
        return self.documents[params["textDocument"]["uri"]]

    def completion(self, params):
        doc = self._document(params)
        text, index = doc.column(params["position"])
        symbols = doc.visible(params["position"])
        builtins = doc.analysis.builtins if doc.analysis else {}
        member = re.search(r"((?:\w+\.)+)\w*$", text[:index])
        if member:
            # Yalnızca yerleşik modüllerin üyeleri bilinir (math., os.path.)
            root, *path = member.group(1)[:-1].split(".")
            if root in symbols:  # `import math as m` yerleşik modülü gösterebilir
                m = re.fullmatch(r"import (\w+)((?:\.\w+)*)( as \w+)?", symbols[root].detail)
                root = m.group(1) if m else None
                path = (m.group(2).split(".")[1:] if m and m.group(3) else []) + path
            target = builtins.get(root)
            if root in libs.LIBRARIES and member.group(1).split(".")[0] in symbols:
                target = libs.load(root)
            for part in path:
                target = target.__dict__.get(part) if isinstance(target, Module) else None
            if not isinstance(target, Module):
                return []
            return [{"label": name, "kind": self._kind(value)}
                    for name, value in sorted(target.__dict__.items())]
        items = [{"label": name, "detail": s.detail,
                  "kind": _KINDS.get(s.detail.split()[0], _VARIABLE)}
                 for name, s in symbols.items()]
        items += [{"label": name, "kind": self._kind(value)}
                  for name, value in builtins.items() if name not in symbols]
        return items + [{"label": word, "kind": _KEYWORD} for word in KEYWORDS]

    @staticmethod
    def _kind(value):
        if isinstance(value, Module):
            return _MODULE
        return _KINDS["let"] if isinstance(value, (int, float, str, list, dict)) else _FUNCTION

    def definition(self, params):
        doc = self._document(params)
        item = doc.name_at(params["position"])
        if item is None or item[3] is None:
            return None
        symbol = item[3]
        return {"uri": doc.uri,
                "range": doc.range(symbol.line, symbol.col, len(symbol.name))}

    def hover(self, params):
        doc = self._document(params)
        item = doc.name_at(params["position"])
        if item is None:
            return None
        line, col, name, symbol = item
        detail = symbol.detail if symbol else f"{name}  # yerleşik"
        return {"contents": {"kind": "markdown", "value": f"```zdl\n{detail}\n```"},
                "range": doc.range(line, col, len(name))}

    def formatting(self, params):
        doc = self._document(params)
        try:
            text, changed = format_source(doc.text)
        except ZdlSyntaxError:
            return []  # hata zaten tanılamada görünüyor
        if not changed:
            return []
        end = {"line": len(doc.lines) - 1, "character": _utf16(doc.lines[-1])}
        return [{"range": {"start": {"line": 0, "character": 0}, "end": end},
                 "newText": text}]


def main():
    return Server(sys.stdin.buffer, sys.stdout.buffer).run()
