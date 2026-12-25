"""VS Code uzantısının dil ile uyumlu kaldığını denetler (Node gerekmez)."""

import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from zdl.evaluator import make_builtins
from zdl.lexer import Lexer
from zdl.parser import Parser
from zdl.runtime import BuiltinFunction, is_class
from zdl.tokens import KEYWORDS

EXT = os.path.join(ROOT, "vscode-extension")


def _load(*parts):
    with open(os.path.join(EXT, *parts), encoding="utf-8") as f:
        return json.load(f)


class VsCodeExtensionTests(unittest.TestCase):
    def test_manifest_paths_exist(self):
        manifest = _load("package.json")
        contributes = manifest["contributes"]
        paths = [manifest["main"], contributes["languages"][0]["configuration"],
                 contributes["grammars"][0]["path"], contributes["snippets"][0]["path"]]
        for path in paths:
            self.assertTrue(os.path.isfile(os.path.join(EXT, path)), path)
        _load("language-configuration.json")

    def test_grammar_knows_every_keyword_and_builtin(self):
        rules = _load("syntaxes", "zdl.tmLanguage.json")["repository"]["expression"]["patterns"]
        words = set()
        for rule in rules:
            for group in re.findall(r"\(([A-Za-z|]+)\)", rule["match"]):
                words.update(group.split("|"))
        builtins = {name for name, value in make_builtins().items()
                    if isinstance(value, BuiltinFunction) or is_class(value)}
        self.assertEqual((set(KEYWORDS) | builtins) - words, set())

    def test_snippets_are_valid_zdl(self):
        snippets = _load("snippets", "zdl.json")
        self.assertLessEqual({"fn", "let", "var", "if", "for", "class"},
                             {s["prefix"] for s in snippets.values()})
        for name, snippet in snippets.items():
            with self.subTest(snippet=name):
                body = snippet["body"]
                text = body if isinstance(body, str) else "\n".join(body)
                source = re.sub(r"\$\{\d+:([^}]*)\}", r"\1", text)
                self.assertNotIn("$", source)
                Parser(Lexer(source + "\n").tokenize()).parse_program()


if __name__ == "__main__":
    unittest.main()
