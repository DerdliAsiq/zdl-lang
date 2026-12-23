"""Regression tests for the ZDL interpreter, stdlib and documentation examples."""

import os
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from zdl.errors import ZdlError, ZdlRuntimeError, ZdlThrowable, ZdlSyntaxError
from zdl.evaluator import Evaluator, Range
from zdl.lexer import Lexer
from zdl.parser import Parser


def run_zdl(source, **kwargs):
    program = Parser(Lexer(source).tokenize()).parse_program()
    out = StringIO()
    with redirect_stdout(out):
        Evaluator(source=source, **kwargs).run(program)
    return out.getvalue()


class ExampleFileTests(unittest.TestCase):
    EXPECTED = {
        "demo.zd": ["0\n1\n2\n3\n4\n"],
        "easy.zd": ["n = 36.0", "concat = (1, 2, 3, 4)", "s[::-1] = dlrow olleh", "done"],
        "phase10.zd": ["pi = 3.141592653589793", "caught: missing attr", "done"],
        "phase2.zd": ["done, k = 2"],
        "phase3.zd": ["5! = 120", "fib(10) = 55", "apply_twice(square, 3) = 81"],
        "phase4.zd": ["piped = [30, 40, 50]", "upper:   HELLO, WORLD!  "],
        "phase5.zd": ["first=1, rest=[2, 3, 4, 5]", "done"],
        "phase6.zd": ["p.sum() = 7", "intro: Person(Ali)", "done"],
        "phase7.zd": ["7 outer: rethrow", "9 ok", "10 caught empty: ''"],
        "phase11.zd": ["assert: bu başarısız", "negatif olamaz", "not precedence: true", "done"],
        "phase12.zd": ["[1, 20, 30, 40, 5]", "swap: 20, 10", "10 20 30 40 1 2 3", "done"],
        "phase13.zd": ["{'b': 2, 'c': 3}",
                       "[(0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 1)]",
                       "[[0, 0, 0], [0, 1, 2], [0, 2, 4]]", "done"],
        "phase14.zd": ["Pamuk miyav Kedi(Pamuk, beyaz)", "hayvan hayvan", "done"],
        "phase15.zd": ["3.14159 12.56636", "ALI", "done"],
        "phase16.zd": ["50", "10.0 100.0", "done"],
        "phase17.zd": ["7", "11 16 3.14159", "done"],
        "phase18.zd": ["Merhaba ZDL", "İkinci satır", "true _zdl_demo.txt",
                       '{"a": [1, true, null]}', "42", "done"],
        "phase19.zd": ["hello + 5", "done"],
        "phase20.zd": ["5", "Kalem: 10", "done"],
        "utils.zd": [],
    }

    def _run_file(self, name):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run(
            [sys.executable, os.path.join(ROOT, "main.py"),
             os.path.join(ROOT, "examples", name)],
            capture_output=True, text=True, env=env, cwd=ROOT,
        )

    def test_examples_run_and_match_expected_output(self):
        examples_dir = os.path.join(ROOT, "examples")
        names = sorted(f for f in os.listdir(examples_dir) if f.endswith(".zd"))
        self.assertEqual(set(names), set(self.EXPECTED) | {"immutable_err.zd"})
        for name, snippets in self.EXPECTED.items():
            with self.subTest(example=name):
                result = self._run_file(name)
                self.assertEqual(result.returncode, 0, result.stderr)
                for snippet in snippets:
                    self.assertIn(snippet, result.stdout)

    def test_immutable_error_example(self):
        result = self._run_file("immutable_err.zd")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Cannot assign to immutable 'x'", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


class CoreRegressionTests(unittest.TestCase):
    def test_python_errors_become_zdl_runtime_errors(self):
        for source in (
            "print(1 / 0)", "print(1 // 0)", "print(1 % 0)",
            "print(int('abc'))", "print(len(5))", "print([1][10])",
            "math.sqrt(-1)",
        ):
            with self.subTest(source=source):
                with self.assertRaises(ZdlRuntimeError):
                    run_zdl(source)

    def test_range_edges(self):
        self.assertEqual(list(Range(5, 0, True, -1)), [5, 4, 3, 2, 1, 0])
        self.assertEqual(list(Range(5, 0, False, -1)), [5, 4, 3, 2, 1])
        self.assertEqual(len(Range(5, 0, True, -1)), 6)
        with self.assertRaises(ZdlRuntimeError):
            Range(0, 5, False, 0)
        with self.assertRaises(ZdlRuntimeError):
            run_zdl("for i in range(0, 10, 0):\n    print(i)")

    def test_higher_order_functions_accept_builtins_and_methods(self):
        out = run_zdl(
            "print(map(len, ['a', 'bb', 'ccc']))\n"
            "print(filter(fn(s): s.isdigit(), ['1', 'a', '2']))\n"
            "class C:\n"
            "    fn double(self, x):\n"
            "        return x * 2\n"
            "let c = C()\n"
            "print(map(c.double, [1, 2, 3]))\n"
        )
        self.assertIn("[1, 2, 3]", out)
        self.assertIn("['1', '2']", out)
        self.assertIn("[2, 4, 6]", out)

    def test_interpolation_with_braces_inside_string_literal(self):
        source = "\n".join([
            'print("{\'}\'}")',
            'print("{\'{\'}")',
        ])
        self.assertEqual(run_zdl(source), "}\n{\n")

    def test_for_tuple_unpacking(self):
        out = run_zdl(
            "for i, item in enumerate(['a', 'b']):\n"
            "    print('{i}: {item}')\n"
        )
        self.assertEqual(out, "0: a\n1: b\n")

    def test_for_unpacking_arity_error(self):
        with self.assertRaises(ZdlRuntimeError):
            run_zdl("for a, b in [1, 2]:\n    print(a)\n")


class V02FeatureTests(unittest.TestCase):
    def test_assert(self):
        out = run_zdl(
            'assert 1 + 1 == 2\n'
            'try:\n'
            '    assert false, "boş"\n'
            'catch AssertionError as e:\n'
            '    print(e)\n'
        )
        self.assertEqual(out, "boş\n")
        with self.assertRaises(ZdlThrowable) as ctx:
            run_zdl('assert false, "x"')
        self.assertEqual(ctx.exception.message, "x")
        self.assertIn("assert false", ctx.exception.source_line)

    def test_multiple_assignment_and_destructuring(self):
        out = run_zdl(
            "let a, b = 1, 2\n"
            "var p, q = 10, 20\n"
            "p, q = q, p\n"
            "let (x, (y, z)) = (1, (2, 3))\n"
            "let [f, s] = [4, 5]\n"
            "print(a, b, p, q, x, y, z, f, s)\n"
        )
        self.assertEqual(out, "1 2 20 10 1 2 3 4 5\n")
        with self.assertRaises(ZdlRuntimeError):
            run_zdl("let a, b = 1, 2, 3\n")

    def test_slice_assignment(self):
        out = run_zdl(
            "var lst = [1, 2, 3, 4, 5]\n"
            "lst[1:4] = [20, 30, 40]\n"
            "print(lst)\n"
            "lst[::2] = [9, 9, 9]\n"
            "print(lst)\n"
        )
        self.assertEqual(out, "[1, 20, 30, 40, 5]\n[9, 20, 9, 40, 9]\n")

    def test_comprehensions(self):
        out = run_zdl(
            "let d = {k: v for k, v in [('a', 1), ('b', 2)] if v > 1}\n"
            "let c = [x * y for x in 0..3 for y in 0..3 if x != y]\n"
            "print(d, c)\n"
        )
        self.assertIn("{'b': 2}", out)
        self.assertIn("[0, 0, 0, 2, 0, 2]", out)

    def test_inheritance_and_super(self):
        out = run_zdl(
            "class A:\n"
            "    let tag = 'A'\n"
            "    fn __init__(self, x):\n"
            "        self.x = x\n"
            "    fn who(self):\n"
            "        return 'A'\n"
            "    fn __str__(self):\n"
            "        return 'A({self.x})'\n"
            "class B(A):\n"
            "    fn __init__(self, x, y):\n"
            "        super().__init__(x)\n"
            "        self.y = y\n"
            "    fn who(self):\n"
            "        return 'B->' + super().who()\n"
            "let b = B(1, 2)\n"
            "print(b.who(), b, b.tag)\n"
        )
        self.assertEqual(out, "B->A A(1) A\n")
        with self.assertRaises(ZdlRuntimeError):
            run_zdl("class A:\n    pass\nclass B(A, A):\n    pass\n")

    def test_static_classmethod_property(self):
        out = run_zdl(
            "class C:\n"
            "    let k = 2\n"
            "    pub static fn dbl(n):\n"
            "        return n * C.k\n"
            "    class fn make(v):\n"
            "        return cls(v)\n"
            "    fn __init__(self, v):\n"
            "        self.v = v\n"
            "    property squared:\n"
            "        get:\n"
            "            return self.v * self.v\n"
            "        set(x):\n"
            "            self.v = x\n"
            "let c = C.make(5)\n"
            "print(C.dbl(3), c.squared)\n"
            "c.squared = 9\n"
            "print(c.v)\n"
        )
        self.assertEqual(out, "6 25\n9\n")

    def test_import_and_modules(self):
        with tempfile.TemporaryDirectory(dir="/tmp/opencode") as base:
            os.makedirs(os.path.join(base, "pack"))
            with open(os.path.join(base, "utils.zd"), "w") as f:
                f.write("fn add(a, b):\n    return a + b\nlet PI = 3\n")
            with open(os.path.join(base, "pack", "__init__.zd"), "w") as f:
                f.write("let version = '1.0'\n")
            with open(os.path.join(base, "cyc.zd"), "w") as f:
                f.write("import cyc\n")
            out = run_zdl(
                "import utils as u\n"
                "from utils import add as plus, PI\n"
                "import pack\n"
                "print(u.add(1, 2), plus(3, 4), PI, pack.version)\n",
                search_paths=[base],
            )
            self.assertEqual(out, "3 7 3 1.0\n")
            with self.assertRaises(ZdlRuntimeError):
                run_zdl("import missing_mod\n", search_paths=[base])
            with self.assertRaises(ZdlRuntimeError):
                run_zdl("import cyc\n", search_paths=[base])

    def test_file_io_os_sys_json(self):
        cwd = os.getcwd()
        with tempfile.TemporaryDirectory(dir="/tmp/opencode") as base:
            try:
                os.chdir(base)
                out = run_zdl(
                    'let p = os.path.join(os.getcwd(), "a.txt")\n'
                    'let f = open(p, "w")\n'
                    'f.write("hi\\n")\n'
                    'f.close()\n'
                    'let g = open(p, "r")\n'
                    'print(g.read().strip())\n'
                    'g.close()\n'
                    'print(os.path.exists(p))\n'
                    'os.remove(p)\n'
                    'print(json.stringify({"a": [1, true, none]}))\n'
                    'print(json.parse(\'{{"x": 42}}\')["x"])\n'
                    'print(len(sys.argv) > 0, sys.platform)\n',
                    argv=["prog.zd"],
                    search_paths=[base],
                )
            finally:
                os.chdir(cwd)
            self.assertIn("hi", out)
            self.assertIn("true", out)
            self.assertIn('{"a": [1, true, null]}', out)
            self.assertIn("42", out)
            self.assertIn(sys.platform, out)

    def test_error_messages_include_source_and_hints(self):
        with self.assertRaises(ZdlRuntimeError) as ctx:
            run_zdl('print(prit("hi"))')
        msg = str(ctx.exception)
        self.assertIn("did you mean 'print'?", msg)
        self.assertIn("1 | print(prit", msg)
        self.assertIn("^", msg)

        with self.assertRaises(ZdlRuntimeError) as ctx:
            run_zdl('let x = "hello" + 5')
        self.assertIn("cannot add str and int", str(ctx.exception))

        with self.assertRaises(ZdlSyntaxError) as ctx:
            Parser(Lexer("if true\n    print(1)\n").tokenize()).parse_program()
        self.assertIn("SyntaxError:", str(ctx.exception))


class DocumentationTests(unittest.TestCase):
    def test_readme_zdl_blocks_parse(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            blocks = re.findall(r"```zdl\n(.*?)```", f.read(), re.S)
        self.assertGreater(len(blocks), 80)
        for i, block in enumerate(blocks, 1):
            with self.subTest(block=i):
                Parser(Lexer(block).tokenize()).parse_program()

    def test_version_and_changelog(self):
        from zdl import __version__
        self.assertEqual(__version__, "0.2.0")
        with open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8") as f:
            self.assertIn("## [0.2.0]", f.read())


if __name__ == "__main__":
    unittest.main()
