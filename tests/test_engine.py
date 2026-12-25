"""Derleyicinin kapsam, kapanış ve sıra kuralları. Beklenen çıktılar, ağaç gezen eski motorla
(v0.4.0) aynıdır."""

import io
import os
import sys
import unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from zdl.errors import ZdlError
from zdl.evaluator import Evaluator
from zdl.lexer import Lexer
from zdl.parser import Parser


def run(source):
    """Çıktı; hata olursa sonuna ilk satırı eklenir."""
    out = io.StringIO()
    with redirect_stdout(out):
        try:
            Evaluator(source=source).run(Parser(Lexer(source).tokenize()).parse_program())
        except ZdlError as e:
            print(str(e).split("\n")[0])
    return out.getvalue()


class EngineTests(unittest.TestCase):
    def check(self, source, expected):
        self.assertEqual(run(source), expected)

    def test_loop_closures_get_their_own_variables(self):
        self.check(
            "var fs = []\nfor i in 0..3:\n    let k = i * 10\n    var c = 0\n    fn art():\n"
            "        c += 1\n        return [i, k, c]\n    fs.append(art)\n    fs.append(fn(): c)\n"
            "print([f() for f in fs], [f() for f in fs])\n"
            "print([h() for h in [fn(): x for x in 0..3]])\n",
            "[[0, 0, 1], 1, [1, 10, 1], 1, [2, 20, 1], 1] "
            "[[0, 0, 2], 2, [1, 10, 2], 2, [2, 20, 2], 2]\n[0, 1, 2]\n")

    def test_recursive_function_and_super_in_loop(self):
        self.check(
            "var l = []\nfor i in 1..4:\n    fn f(n): return 1 if n == 0 else n * f(n - 1) + i\n"
            "    class A:\n        fn __init__(self): super().__init__()\n"
            "        fn al(self): return i\n    l.append([f, A()])\n"
            "print([p[0](2) for p in l], [p[1].al() for p in l])", "[5, 8, 11] [1, 2, 3]\n")

    def test_shadowing_starts_at_the_declaration(self):
        self.check("let x = 1\nif true:\n    print(x)\n    let x = 2\n    print(x)\n"
                   "fn f():\n    print(x)\n    let x = 5\n    return x\nprint(f(), x)\n"
                   "print(len([1]))\nlet len = 5\nprint(len)", "1\n2\n1\n5 1\n1\n5\n")
        self.check("fn g(): return sum([1, 2])\nprint(g())\nlet sum = fn(x): 'benim'\nprint(g())",
                   "3\nbenim\n")

    def test_parameters_with_the_same_name(self):
        self.check("fn dis(b):\n    fn ic(a, b=b + 1): return [a, b]\n    return ic(0)\nprint(dis(5))\n"
                   "print((fn(x, y=x): [x, y])(3), (fn(a): (fn(a): a)(a + 1))(1))",
                   "[0, 6]\n[3, 3] 2\n")

    def test_nested_functions_update_outer_variables(self):
        self.check("fn f():\n    var n = 0\n    fn g():\n        fn h(): n += 1\n        h()\n        h()\n"
                   "    g()\n    return n\nvar t = 0\nfn u(): t += f()\nu()\nu()\nprint(t)", "4\n")

    def test_assignment_order_and_aliasing(self):
        self.check("var a = [1]\nlet b = a\na += [2]\nprint(a, b)\nvar t = 1\n"
                   "fn yan():\n    t += 10\n    return 1\nt += yan()\nprint(t)\n"
                   "var p, q = 1, 2\np, q = q, p\nprint(p, q)", "[1, 2] [1]\n12\n2 1\n")

    def test_del(self):
        self.check("var a = 1\nif true:\n    var a = 2\n    del a\n    print(a)\n    a = 3\nprint(a)\n"
                   "del a\na = 5", "1\n3\nRuntimeError: 'a' is not defined (line 9, col 1)\n")
        self.check("var a = 1\nif false: del a\nlet a = 2",
                   "RuntimeError: 'a' is already defined (line 3, col 1)\n")

    def test_control_flow_in_finally(self):
        self.check("fn f():\n    for i in 0..5:\n        try:\n            if i == 1: continue\n"
                   "            if i == 3: return i\n            print('t', i)\n        finally:\n"
                   "            print('f', i)\nprint(f())\nfn g():\n    try: return 1\n"
                   "    finally: return 2\nprint(g())", "t 0\nf 0\nf 1\nt 2\nf 2\nf 3\n3\n2\n")

    def test_method_wins_over_attribute_of_the_same_name(self):
        self.check("class A:\n    fn __init__(self): self.ad = 'x'\n    fn ad(self): return 'metot'\n"
                   "print(A().ad, A().ad())", "x metot\n")

    def test_match_bindings(self):
        self.check("for v in [[1, 2], [3, 4], [5, 5], 7]:\n    match v:\n"
                   "        case [1, q] | [q, 4]: print(q)\n        case [a, b] if a == b:\n"
                   "            let f = fn(): a\n            print(f())\n        case x if x > 5: print('b', x)",
                   "2\n3\n5\nb 7\n")

    def test_python_does_not_leak(self):
        for source, message in (
            ("'a'.encode()", "'str' has no method 'encode'"), ("(1).real", "Type 'int' has no"),
            ("fn f(): pass\nf.__name__", "has no attribute '__name__'"), ("eval('1')", "not defined"),
            ("class A: pass\nA.k = 5", "Cannot set attribute 'k' on 'class'"),
            ("'a'.upper", "has no attribute 'upper'"), ("__builtins__", "not defined"),
            ("let lambda = 1\nlet None = 2\nprint(lambda, None)", "1 2"),
        ):
            with self.subTest(source=source):
                self.assertIn(message, run(source))

    def test_deep_recursion(self):
        depth = 1500
        self.check(f"fn f(n): return 0 if n == 0 else 1 + f(n - 1)\nprint(f({depth}))", f"{depth}\n")
        self.assertIn("maximum recursion depth", run("fn f(): return f()\nf()"))


if __name__ == "__main__":
    unittest.main()
