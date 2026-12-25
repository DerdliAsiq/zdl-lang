"""`zdl lsp` testleri: gerçek süreçle protokol, doğrudan Server ile istekler."""

import io
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from zdl.lsp import Server

URI = "file:///a.zd"


def frame(message):
    body = json.dumps(dict(jsonrpc="2.0", **message)).encode("utf-8")
    return b"Content-Length: %d\r\n\r\n" % len(body) + body


def unframe(data):
    messages, stream = [], io.BytesIO(data)
    while True:
        header = stream.readline()
        if not header:
            return messages
        stream.readline()
        messages.append(json.loads(stream.read(int(header.split(b":")[1])).decode("utf-8")))


class LspTests(unittest.TestCase):
    def setUp(self):
        self.server = Server(io.BytesIO(), io.BytesIO())

    def _send(self, message):
        self.server.writer = io.BytesIO()
        self.server.handle(message)
        return unframe(self.server.writer.getvalue())

    def _open(self, text):
        sent = self._send({"method": "textDocument/didOpen",
                           "params": {"textDocument": {"uri": URI, "text": text}}})
        return sent[0]["params"]["diagnostics"]

    def _change(self, text):
        sent = self._send({"method": "textDocument/didChange", "params": {
            "textDocument": {"uri": URI}, "contentChanges": [{"text": text}]}})
        return sent[0]["params"]["diagnostics"]

    def _ask(self, method, line=0, character=0):
        reply, = self._send({"id": 1, "method": "textDocument/" + method, "params": {
            "textDocument": {"uri": URI}, "position": {"line": line, "character": character}}})
        self.assertNotIn("error", reply)
        return reply["result"]

    def _labels(self, line, character):
        return {item["label"] for item in self._ask("completion", line, character)}

    def test_process_lifecycle(self):
        messages = [
            {"id": 1, "method": "initialize", "params": {}},
            {"method": "initialized", "params": {}},
            {"method": "textDocument/didOpen",
             "params": {"textDocument": {"uri": URI, "text": "print(yok)"}}},
            {"id": 2, "method": "bilinmeyen"},
            {"id": 3, "method": "shutdown"},
            {"method": "exit"},
        ]
        res = subprocess.run([sys.executable, os.path.join(ROOT, "main.py"), "lsp"],
                             input=b"".join(map(frame, messages)), stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, timeout=30)
        self.assertEqual((res.returncode, res.stderr), (0, b""))
        init, diagnostics, unknown, shutdown = unframe(res.stdout)
        self.assertTrue(init["result"]["capabilities"]["hoverProvider"])
        self.assertIn("'yok' is not defined",
                      diagnostics["params"]["diagnostics"][0]["message"])
        self.assertEqual(unknown["error"]["code"], -32601)
        self.assertEqual(shutdown, {"jsonrpc": "2.0", "id": 3, "result": None})

    def test_diagnostics(self):
        problem, = self._open("let a = 1\nprint(prit)")
        self.assertEqual(problem["message"], "'prit' is not defined\ndid you mean 'print'?")
        self.assertEqual(problem["range"], {"start": {"line": 1, "character": 6},
                                            "end": {"line": 1, "character": 10}})
        self.assertEqual(self._change("let a = 1"), [])
        self.assertEqual(self._change("let = 1")[0]["range"]["start"],
                         {"line": 0, "character": 4})

    def test_utf16_columns(self):
        problem, = self._open('print("😀", yok)')
        self.assertEqual(problem["range"]["start"]["character"], 12)
        self._open('let ad = 1\nprint("😀", ad)')
        self.assertEqual(self._ask("definition", 1, 13)["range"]["start"],
                         {"line": 0, "character": 4})

    def test_definition_and_hover_respect_scope(self):
        self._open("let x = 1\nfn f(a, *x):\n    return x\nprint(x, f(1))")
        self.assertEqual(self._ask("definition", 2, 11)["range"]["start"],
                         {"line": 1, "character": 9})
        self.assertEqual(self._ask("definition", 3, 6)["range"]["start"],
                         {"line": 0, "character": 4})
        self.assertIn("fn f(a, *x)", self._ask("hover", 3, 9)["contents"]["value"])
        self.assertIn("yerleşik", self._ask("hover", 3, 1)["contents"]["value"])
        self.assertIsNone(self._ask("definition", 3, 1))
        self._open("fn g(a, b='x', *c, **e):\n    return b\ng(1, b=2)")
        self.assertIn("fn g(a, b='x', *c, **e)", self._ask("hover", 2, 0)["contents"]["value"])
        self.assertEqual(self._ask("definition", 1, 11)["range"]["start"]["character"], 8)
        self._open("let x = 1\nfn f(a, *x):\n    return x\nprint(x, f(1))")
        self.assertIsNone(self._ask("hover", 0, 9))

    def test_completion(self):
        self._open("let dis = 1\nfn f(par):\n    let ic = 2\n    print(ic)\nprint(dis)\n")
        self.assertLessEqual({"dis", "f", "par", "ic", "print", "math", "while"},
                             self._labels(3, 10))
        self.assertFalse({"par", "ic"} & self._labels(4, 6))

    def test_completion_of_imported_library(self):
        self._open("import regex as r\nr.find\n")
        self.assertLessEqual({"find", "match", "Match"}, self._labels(1, 2))

    def test_completion_in_broken_code_uses_last_good_analysis(self):
        self._open("fn f(par):\n    let ic = 2\n")
        self.assertTrue(self._change("fn f(par):\n    let ic = 2\n    print(i"))
        self.assertLessEqual({"ic", "par"}, self._labels(2, 11))
        self._change("math.")
        self.assertIn("sqrt", self._labels(0, 5))
        self._change("os.path.ex")
        self.assertEqual(self._labels(0, 10) & {"exists", "print"}, {"exists"})
        self._change("import math.stats as st\nimport math")
        self._change("import math.stats as st\nimport math\nst.")
        self.assertIn("median", self._labels(2, 3))
        self._change("import math.stats as st\nimport math\nmath.matrix.")
        self.assertIn("det", self._labels(2, 12))
        self._change("bilinmeyen.")
        self.assertEqual(self._labels(0, 11), set())

    def test_inline_block_scope(self):
        self._open("fn f(ic): return ic\nlet dis = 1\nprint(dis)")
        self.assertFalse({"ic"} & self._labels(2, 6))
        self.assertEqual(self._ask("definition", 0, 17)["range"]["start"]["character"], 5)

    def test_formatting(self):
        self._open("if true:\n  print(1)")
        edit, = self._ask("formatting")
        self.assertEqual(edit["newText"], "if true:\n    print(1)\n")
        self.assertEqual(edit["range"]["end"], {"line": 1, "character": 10})
        self._change("if true")
        self.assertEqual(self._ask("formatting"), [])

    def test_bad_request_does_not_stop_server(self):
        stderr, sys.stderr = sys.stderr, io.StringIO()
        try:
            reply, = self._send({"id": 9, "method": "textDocument/hover", "params": {}})
        finally:
            sys.stderr = stderr
        self.assertEqual(reply["error"]["code"], -32603)


if __name__ == "__main__":
    unittest.main()
