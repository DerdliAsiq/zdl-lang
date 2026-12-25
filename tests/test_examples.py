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
        "phase21.zd": ["kapat db ValueError\nyakalandı: bozuk\nmerhaba\n6 10 11",
                       "çağrı [1, 2]\n30\nD>B>C>A\ndone"],
        "phase22.zd": ["4.0 3.0 120 12\n5.0 10 true\n[2, 3, 5, 7, 11, 13, 17, 19]",
                       "{2: 3, 3: 2, 5: 1} [1, 2, 3, 4, 6, 12] 55\n1 3 10 [15, 15]",
                       "85 87.5 81.25\n5 [[5, 5], [5, 10]]\n[1, 3]\n6.0\n3.0\n1.414214\ndone"],
        "phase23.zd": ["Merhaba Ali! Merhaba Ayşe? Hey Can!\n[1] [2]\nSelam Ece!\na-b.\n",
                       "['armut', 'kivi', 'nar'] -5\n(1, 3) true true 2 2 (10, 20)\n[1, 2] true (0, 1)"],
        "lib_text.zd": ["Ali 0532\nEce 0555\npin **** 12", "26.12.2026 2027-01-02 6", "done"],
        "lib_data.zd": ["2 0 [['elma', 2]]", "yangın 1", "23416728348467685 40\ndone"],
        "lib_files.zd": ["Ali 91\nEce 101", "['ayar.ini', 'notlar.csv']", "done"],
        "lib_numbers.zd": ["false true\nToplam: 2,469.00 TL 2.68\n1/2 2j", "true false", "done"],
        "lib_system.zd": ["{'dosya': 'a.txt', 'tekrar': 3, 'sessiz': false}", "renksiz true", "done"],
        "phase24.zd": ["1234.57 1,234.6 00042 25.6% [sol   ] [  orta  ]\nBirinci satır\n"
                       "  girinti korunur, \"tırnak\" serbest\ntoplam: 3\n"
                       "255 5 1000000 1500.0 2 7 4 -6 16\n"
                       "['eksi bir', 'negatif', 'tam sayı', 'metin', 'boş', 'başka']\nbos is none\n"
                       "0 1 2 \n2 Merhaba Dünya a | 5\nbir\niki\n[true, none]\ndone"],
        "tahmin.zd": ["Lütfen bir sayı yaz", "1 ile 100 arasında olmalı", "Bildin!"],
        "utils.zd": [],
    }

    INPUT = {"tahmin.zd": "abc\n500\n" + "\n".join(map(str, range(1, 101)))}

    def _run_file(self, name):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run(
            [sys.executable, os.path.join(ROOT, "main.py"),
             os.path.join(ROOT, "examples", name)],
            capture_output=True, text=True, env=env, cwd=ROOT,
            input=self.INPUT.get(name, ""),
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


class ErrorReportingTests(unittest.TestCase):
    def _error(self, source, cls=ZdlError, **kwargs):
        with self.assertRaises(cls) as ctx:
            run_zdl(source, **kwargs)
        return ctx.exception

    def test_no_raw_python_errors(self):
        for source in (
            "let x = -'a'", "let d = {[1]: 2}", "let d = {[k]: k for k in [1]}",
            "print([1, 2][::0])", "var l = [1, 2, 3]\nl[::2] = [1]",
            "print('{10 ** 5000}')" if sys.version_info >= (3, 11) else "-'a'",
            "fn f(n):\n    return f(n + 1)\nf(0)",
        ):
            with self.subTest(source=source):
                self.assertIsNotNone(self._error(source, ZdlRuntimeError).line)
        for source in ("print(2²)", "print(" + "(" * 5000 + "1" + ")" * 5000 + ")"):
            with self.subTest(source=source[:20]):
                self._error(source, ZdlSyntaxError)

    def test_recursion_depth_not_reduced(self):
        src = "fn f(n):\n    if n == 0:\n        return 0\n    return f(n - 1)\nprint(f(150))\n"
        self.assertEqual(run_zdl(src), "0\n")

    def test_control_flow_outside_its_block(self):
        for source in (
            "return 5", "break", "continue", "if true:\n    return 1",
            "for i in 0..3:\n    fn f():\n        break\n    f()",
        ):
            with self.subTest(source=source):
                self.assertIn("outside", str(self._error(source, ZdlSyntaxError)))
        self.assertEqual(run_zdl(
            "fn f():\n    for i in 0..5:\n        if i == 1:\n            continue\n"
            "        if i == 3:\n            return i\nprint(f())\n"), "3\n")

    def test_statements_must_be_on_separate_lines(self):
        for source in ("let x = 1 let y = 2", "print(1) print(2)",
                       "if true:\n    print(1) print(2)"):
            with self.subTest(source=source):
                self.assertIn("Expected NEWLINE", str(self._error(source, ZdlSyntaxError)))

    def test_interpolation_errors(self):
        self._error("let a = 1\nprint('{a b}')", ZdlSyntaxError)
        for source, col in (("\n\nprint('x {yok}')", 11), ("\n\nprint('{1 + yok}')", 13)):
            err = self._error(source, ZdlRuntimeError)
            self.assertEqual((err.line, err.col), (3, col))
        self.assertEqual(run_zdl("let a = 1\nprint('{ a }')"), "1\n")

    def test_lexer_errors_have_position(self):
        for source, line, col in (
            ("let a = 1\nlet s = 'abc", 2, 9), ("let a = 1 ? 2", 1, 11),
            ("print(1))", 1, 9), ("if true:\n\tprint(1)", 2, 1),
            ("if true:\n    print(1)\n  print(2)", 3, 3),
        ):
            with self.subTest(source=source):
                err = self._error(source, ZdlSyntaxError)
                self.assertEqual((err.line, err.col), (line, col))

    def test_redefinition_has_line(self):
        err = self._error("let x = 1\nlet x = 2", ZdlRuntimeError)
        self.assertEqual(err.line, 2)
        self.assertIn("2 | let x = 2", str(err))


class ModuleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = tmp.name

    def _write(self, rel, text):
        path = os.path.join(self.base, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def _run(self, source):
        return run_zdl(source, filename="main.zd", search_paths=[self.base])

    def test_errors_point_to_defining_file(self):
        path = self._write("m.zd", "fn boom():\n    return 1 / 0\n"
                                   "let lam = fn(x): x / 0\n"
                                   "class A:\n    property p:\n        get:\n"
                                   "            return 1 / 0\n")
        bad = self._write("bad.zd", "let a = 1\nlet b = = 2\n")
        for source, file, line, text in (
            ("import m\n\nm.boom()", path, 2, "return 1 / 0"),
            ("import m\n\nm.lam(1)", path, 3, "let lam"),
            ("from m import A\nclass B(A):\n    let k = 1\nB().p", path, 7, "return 1 / 0"),
            ("import m\n\nm.boom(1)", "main.zd", 3, "m.boom(1)"),
            ("import bad", bad, 2, "let b = = 2"),
        ):
            with self.subTest(source=source):
                with self.assertRaises(ZdlError) as ctx:
                    self._run(source)
                err = ctx.exception
                self.assertEqual((os.path.realpath(err.filename) if file != "main.zd"
                                  else err.filename, err.line),
                                 (os.path.realpath(file) if file != "main.zd" else file, line))
                self.assertIn(text, err.source_line)

    def test_inherited_property_uses_its_own_module(self):
        self._write("m.zd", "let K = 7\nclass A:\n    property p:\n        get:\n"
                            "            return K\n")
        self.assertEqual(self._run(
            "from m import A\nclass B(A):\n    let k = 1\nprint(B().p)"), "7\n")

    def test_class_called_through_module(self):
        self._write("m.zd", "class A:\n    fn __init__(self, x):\n        self.x = x\n")
        self.assertEqual(self._run("import m\nprint(m.A(3).x)"), "3\n")

    def test_dotted_import(self):
        self._write("ns/a.zd", "let A = 1\n")
        self._write("ns/b.zd", "let B = 2\n")
        self._write("pack/__init__.zd", "import pack.utils\nlet V = pack.utils.A + 1\n")
        self._write("pack/utils.zd", "let A = 3\n")
        self.assertEqual(self._run(
            "import ns.a\nimport ns.b\nimport pack\nimport pack.utils\n"
            "import pack.utils as u\n"
            "print(ns.a.A, ns.b.B, pack.V, pack.utils.A, u.A)"), "1 2 4 3 3\n")
        with self.assertRaises(ZdlRuntimeError):
            self._run("import ns.yok")

    def test_unreadable_module(self):
        with open(os.path.join(self.base, "bin.zd"), "wb") as f:
            f.write(b"\xff\xfe")
        with self.assertRaisesRegex(ZdlRuntimeError, "cannot read module"):
            self._run("import bin")


class V04BasicsTests(unittest.TestCase):
    CATCH = "try:\n    {}\ncatch {} as e:\n    print('{}', e)\n"

    def test_data_errors_are_catchable(self):
        for source, kind in (
            ("int('x')", "ValueError"), ("1 / 0", "ZeroDivisionError"), ("[1][5]", "IndexError"),
            ("{'a': 1}['b']", "KeyError"), ("open('/yok/a')", "FileNotFoundError"),
            ("open('/yok/a')", "OSError"), ("'a' + 1", "TypeError"), ("math.sqrt(-1)", "ValueError"),
            ("json.parse('x')", "ValueError"), ("let [a] = [1, 2]", "ValueError"),
            ("[x for x in 5]", "TypeError"), ("os.listdir('/yok')", "OSError"),
            ("assert false, 'm'", "AssertionError"), ("[].pop()", "IndexError"),
            ("reduce([], fn(a, b): a)", "ValueError"), ("-'a'", "TypeError"),
        ):
            with self.subTest(source=source, kind=kind):
                block = f"try:\n    {source}\ncatch {kind} as e:\n    print('ok')\n"
                self.assertEqual(run_zdl(block), "ok\n")
                self.assertEqual(run_zdl(block.replace(kind, "Error")), "ok\n")
        self.assertEqual(run_zdl(self.CATCH.format("int('x')", "ValueError", "v")),
                         "v invalid literal for int() with base 10: 'x'\n")

    def test_program_errors_are_not_catchable(self):
        for source in ("yok", "let x = 1\n    x = 2", "len()", "(fn(a): a)()", "'a'.yok()",
                       "throw 5", "(fn(f): f(f))(fn(f): f(f))"):
            with self.subTest(source=source):
                with self.assertRaises(ZdlRuntimeError):
                    run_zdl(f"try:\n    {source}\ncatch:\n    print('gizlendi')\n")

    def test_custom_errors_and_catch_order(self):
        source = (
            "class A(ValueError):\n    pass\n"
            "class B(A):\n    fn __init__(self, kod):\n        super().__init__('kod {kod}')\n"
            "        self.kod = kod\n"
            "class C(Error):\n    fn __str__(self):\n        return 'ozel'\n"
            "fn f(e):\n    try:\n        throw e\n"
            "    catch KeyError:\n        return 'key'\n"
            "    catch B as x:\n        return [x.kod, x.message]\n"
            "    catch ValueError as x:\n        return x if isinstance(x, str) else x.message\n"
            "    catch as x:\n        return str(x)\n"
            "print(f(B(5)), f(A('a')), f(ValueError('v')), f(C()), f(KeyError()))\n")
        self.assertEqual(run_zdl(source), "[5, 'kod 5'] a v ozel key\n")
        with self.assertRaises(ZdlThrowable) as ctx:
            run_zdl("class A(Error):\n    pass\ntry:\n    throw A('m')\ncatch ValueError:\n    pass")
        self.assertEqual((str(ctx.exception).split("\n")[0], ctx.exception.line), ("A: m", 4))
        with self.assertRaises(ZdlSyntaxError):
            run_zdl("try:\n    pass\ncatch:\n    pass\ncatch ValueError:\n    pass")
        with self.assertRaisesRegex(ZdlRuntimeError, "not an error class"):
            run_zdl("let x = 1\ntry:\n    1 / 0\ncatch x:\n    pass")

    def test_error_class_is_shared_between_files(self):
        with tempfile.TemporaryDirectory() as base:
            with open(os.path.join(base, "m.zd"), "w") as f:
                f.write("class Ozel(ValueError):\n    pass\nfn at():\n    throw Ozel('m')\n")
            self.assertEqual(run_zdl(
                "import m\ntry:\n    m.at()\ncatch ValueError as e:\n    print(e.message)\n",
                search_paths=[base]), "m\n")

    def test_types(self):
        self.assertEqual(run_zdl(
            "print(type(5), type('a'), type(none), type(true) == bool, type([]) == list)\n"
            "class A:\n    pass\nclass B(A):\n    pass\n"
            "print(type(B()), isinstance(B(), A), isinstance(A(), B), isinstance(5, (str, int)))\n"
            "print(isinstance(true, int), isinstance(1, float))\n"),
            "<type int> <type str> <type none> true true\n"
            "<class B> true false true\nfalse false\n")

    def test_new_builtins(self):
        self.assertEqual(run_zdl(
            "print(list('ab'), tuple([1]), dict([['a', 1]]), set([2, 1, 2]), list())\n"
            "print(ord('a'), chr(98), abs(-2), round(2.567, 1), min(2, 1), max([1, 3]), int('ff', 16))\n"),
            "['a', 'b'] (1,) {'a': 1} {1, 2} []\n97 b 2 2.6 1 3 255\n")

    def test_print_uses_zdl_spelling_inside_containers(self):
        self.assertEqual(run_zdl("var l = [true, none, {'a': false}]\nl.append(l)\nprint(l)"),
                         "[true, none, {'a': false}, ...]\n")

    def test_builtin_names_can_be_reused(self):
        self.assertEqual(run_zdl("let sum = 5\nfn list(x):\n    return x\n"
                                 "from time import time\nprint(sum, list(1), time() > 0)"),
                         "5 1 true\n")
        with self.assertRaisesRegex(ZdlRuntimeError, "immutable 'print'"):
            run_zdl("print = 5")

    def test_input_eof(self):
        stdin, sys.stdin = sys.stdin, StringIO("ad\n")
        try:
            self.assertEqual(run_zdl("print(input())\ntry:\n    input('? ')\n"
                                     "catch EOFError:\n    print('bitti')"), "ad\n? bitti\n")
        finally:
            sys.stdin = stdin


class V04FunctionTests(unittest.TestCase):
    F = "fn f(a, b=2, *r, **k):\n    return [a, b, r, k]\n"

    def _fails(self, source, text, cls=ZdlRuntimeError):
        with self.assertRaises(cls) as ctx:
            run_zdl(source)
        self.assertIn(text, str(ctx.exception))

    def test_argument_binding(self):
        for call, expected in (
            ("f(1)", "[1, 2, [], {}]"), ("f(1, 3, 4, 5)", "[1, 3, [4, 5], {}]"),
            ("f(b=1, a=0)", "[0, 1, [], {}]"), ("f(1, z=9)", "[1, 2, [], {'z': 9}]"),
            ("f(*[1, 5], **{'z': 1})", "[1, 5, [], {'z': 1}]"), ("f(**{'a': 7})", "[7, 2, [], {}]"),
            ("(1 |> f(b=3))", "[1, 3, [], {}]"),
        ):
            with self.subTest(call=call):
                self.assertEqual(run_zdl(self.F + f"print({call})"), expected + "\n")

    def test_argument_errors(self):
        g = "fn g(a, b=1):\n    return a\n"
        for source, text in (
            (g + "g()", "missing argument 'a'"), (g + "g(1, 2, 3)", "at most 2 arguments, got 3"),
            (g + "g(1, a=2)", "got 'a' twice"), (g + "g(1, c=2)", "unexpected named argument 'c'"),
            (g + "g(1, **{'b': 1}, **{'b': 2})", "given twice"), (g + "g(**5)", "needs a dict"),
            ("len(x=1)", "unexpected named argument 'x'"), ("[1].append(x=1)", "unexpected named"),
            ("class A:\n    pass\nA(x=1)", "takes 0 arguments"),
            ("fn h(a, b):\n    return a\nh(1)", "takes 2 arguments, got 1"),
        ):
            with self.subTest(source=source):
                self._fails(source, text)
        for source, text in (
            ("fn f(a=1, b):\n    pass", "without a default"), ("fn f(a, a):\n    pass", "Duplicate"),
            ("f(a=1, 2)", "Positional argument"), ("f(a=1, a=2)", "Repeated"),
            ("fn f(**k, a):\n    pass", "Expected RPAREN"),
        ):
            with self.subTest(source=source):
                self._fails(source, text, ZdlSyntaxError)

    def test_defaults_are_fresh_and_see_earlier_parameters(self):
        self.assertEqual(run_zdl(
            "let taban = 10\nfn f(a, b=a + taban, l=[]):\n    l.append(b)\n    return l\n"
            "print(f(1), f(2), f(1, 5))\nlet g = fn(x, y=2): x * y\nprint(g(3), g(3, y=5))"),
            "[11] [12] [5]\n6 15\n")
        with self.assertRaises(ZdlRuntimeError) as ctx:
            run_zdl("fn f(a=1 / 0):\n    pass\n\nf()")
        self.assertEqual(ctx.exception.line, 1)

    def test_methods_and_decorators_take_named_arguments(self):
        self.assertEqual(run_zdl(
            "fn d(f):\n    return fn(*a, **k): f(*a, **k)\n"
            "class A:\n    fn __init__(self, x=1):\n        self.x = x\n"
            "    @d\n    fn m(self, y=2):\n        return self.x + y\n"
            "    @d\n    class fn yap(x=5):\n        return cls(x=x).x\n"
            "class B(A):\n    fn __init__(self, **k):\n        super().__init__(**k)\n"
            "print(A().m(), A(x=5).m(y=1), A.yap(x=7), B(x=3).x)"), "3 6 7 3\n")

    def test_named_arguments_of_builtins(self):
        self.assertEqual(run_zdl(
            "var l = [3, 1, 2]\nl.sort(reverse=true)\nprint(l, sorted(l, key=fn(x): -x), end='|\\n')\n"
            "print(min('bb', 'a', key=len), math.isclose(1, 1.05, rel_tol=0.1), math.prod([2], start=3))"),
            "[3, 2, 1] [3, 2, 1]|\na true 6\n")

    def test_functions_stored_in_attributes(self):
        self.assertEqual(run_zdl(
            "class A:\n    let g = fn(x): x + 1\n    fn __init__(self):\n        self.f = fn(x): x * 2\n"
            "print(A().f(4), A().g(1), A.g(2))"), "8 2 3\n")
        self._fails("class A:\n    pass\nA().yok()", "has no method 'yok'")

    def test_special_methods(self):
        self.assertEqual(run_zdl(
            "class S:\n    fn __init__(self):\n        self.d = [1, 2]\n"
            "    fn __iter__(self):\n        return self.d\n    fn __len__(self):\n        return len(self.d)\n"
            "    fn __setitem__(self, i, v):\n        self.d[i] = v\n"
            "    fn __getitem__(self, i):\n        return self.d[i]\n"
            "    fn __radd__(self, o):\n        return ['r', o]\n    fn __neg__(self):\n        return 'neg'\n"
            "let s = S()\ns[0] = 9\ns[1] += 5\n"
            "print(list(s), len(s), 7 in s, sum(s), 1 + s, -s, map(fn(x): x, s), sorted(s))\n"
            "class B:\n    fn __len__(self):\n        return 0\n"
            "print('bos' if not B() else 'dolu', bool(S()))\n"
            "class C:\n    fn __call__(self, x=1):\n        return x\nprint(C()(x=4), map(C(), [1, 2]))\n"
            "class E:\n    fn __init__(self, v):\n        self.v = v\n"
            "    fn __eq__(self, o):\n        return self.v == o.v\n"
            "print(E(1) == E(1), E(1) != E(1), E(1) in [E(2), E(1)], [E(1)] == [E(1)])\n"),
            "[9, 7] 2 true 16 ['r', 1] neg [9, 7] [7, 9]\nbos true\n4 [1, 2]\ntrue false true true\n")
        plain = "class A:\n    pass\nlet a = A()\n"
        self.assertEqual(run_zdl(plain + "print(a == a, a == A(), bool(a), {a: 1}[a])"),
                         "true false true 1\n")
        for source in ("a + 1", "len(a)", "a[0]", "list(a)", "for x in a:\n    pass", "1 in a", "a < a"):
            with self.subTest(source=source):
                with self.assertRaises(ZdlRuntimeError) as ctx:
                    run_zdl(plain + source)
                self.assertEqual(ctx.exception.type_name, "TypeError")
        self._fails("class E:\n    fn __eq__(self, o):\n        return true\nlet d = {E(): 1}", "__hash__")


class V04SyntaxTests(unittest.TestCase):
    def _fails(self, source, text, cls=ZdlSyntaxError):
        with self.assertRaises(cls) as ctx:
            run_zdl(source)
        self.assertIn(text, str(ctx.exception))
        return ctx.exception

    def test_numbers(self):
        self.assertEqual(run_zdl("print(0xff, 0B11, 0o17, 1_0, 2e3, 1.5E-2, 007, [x for x in 1..3])"),
                         "255 3 15 10 2000.0 0.015 7 [1, 2]\n")
        for bad in ("0x", "1_", "1__0", "1abc", "0b12", "1e", "2²"):
            with self.subTest(number=bad):
                self._fails(f"let x = {bad}", "Invalid number")

    def test_operator_precedence_matches_python(self):
        for expr in ("1 | 2 ^ 3 & 4 << 1 + 2 * 3", "~1 + 2", "10 - 3 - 2", "2 ** 3 ** 2", "-2 ** 2",
                     "1 + 2 << 3 - 1", "7 & 3 == 3", "8 // 3 * 2 % 5", "100 >> 2 >> 1"):
            with self.subTest(expr=expr):
                self.assertEqual(run_zdl(f"print(({expr}) + 0)"), f"{(eval(expr)) + 0}\n")
        self.assertEqual(run_zdl("var x = 6\nx |= 1\nx &= 5\nx <<= 2\nx >>= 1\nx ^= 1\nprint(x)\n"
                                 "print([1, 2] |> len, 1 | 2 |> str, set([1]) | set([2]))"),
                         "11\n2 3 {1, 2}\n")

    def test_is(self):
        self.assertEqual(run_zdl(
            "let a = [1]\nlet b = a\nprint(a is b, a is [1], a is not [1], none is none, 1000 is 1000,"
            " 1 is 1.0, true is 1, type(5) is int, not a is b)"),
            "true false true true true false false true false\n")

    def test_format_spec(self):
        self.assertEqual(run_zdl(
            "let d = {'k': 3.14159}\nlet l = [1, 2, 3]\n"
            "print(\"{d['k']:.2f}|{l[0:2]}|{len(l):>3}|{none:>5}|{true:6}|{255:x}|{map(l, fn(x): x)}\")"),
            "3.14|[1, 2]|  3| none|true  |ff|[1, 2, 3]\n")
        self.assertEqual(self._fails("let x = 'a'\nprint('{x:.2z}')", "format", ZdlRuntimeError).line, 2)

    def test_triple_quoted_strings(self):
        self.assertEqual(run_zdl('let s = """a\n\n  "b" \'c\' # d\n\\t{1 + 1} \\""" e"""\nprint(s, 1)\nprint(\'\'\'x\'\'\')'),
                         'a\n\n  "b" \'c\' # d\n\t2 """ e 1\nx\n')
        self.assertEqual(run_zdl('if true:\n    print(len("""\nab\n"""), """x\n"""\n)\nprint(2)'),
                         "4 x\n\n2\n")
        self.assertEqual(self._fails('let a = 1\nlet s = """x\ny', "Unterminated").line, 2)
        err = self._fails('let s = """a\nb {yok}"""', "not defined", ZdlRuntimeError)
        self.assertEqual((err.line, err.col), (2, 4))
        self.assertEqual(self._fails('let s = """a\n"""\nlet = 1', "SyntaxError").line, 3)

    def test_inline_blocks(self):
        self.assertEqual(run_zdl(
            "fn f(x): return x + 1\nif false: print(1)\nelif true: print(f(1))\nelse: print(3)\n"
            "class A: pass\nvar i = 0\nwhile i < 2: i += 1\nprint(i, type(A()))\n"
            "try: 1 / 0\ncatch: print('y')\nfinally: print('son')\n"
            "if true:\n    for x in [1]: print(x)\n    print('ic')\n"),
            "2\n2 <class A>\ny\nson\n1\nic\n")
        self._fails("if true: if true: print(1)", "own line")
        self._fails("if true: print(1) print(2)", "Expected NEWLINE")

    def test_patterns(self):
        source = ("class A: pass\nclass B(A): pass\nfn f(x):\n    match x:\n"
                  "        case -1 | -2.5: return 'neg'\n        case -9..-3: return 'aralik'\n"
                  "        case A(): return 'A'\n        case [int(), *r]: return r\n"
                  "        case _: return 'yok'\n"
                  "print([f(x) for x in [-1, -2.5, -5, -3, B(), [1, 2], ['a']]])")
        self.assertEqual(run_zdl(source),
                         "['neg', 'neg', 'aralik', 'yok', 'A', [2], 'yok']\n")
        self._fails("match 1:\n    case Yok(): print(1)", "not defined", ZdlRuntimeError)

    def test_methods(self):
        self.assertEqual(run_zdl(
            "print('a b'.title(), 'ab'.capitalize(), 'xax'.strip('x'), 'a\\nb'.splitlines(), "
            "', '.join([1, true]), 'a,b,c'.split(',', 1), (1, 1).count(1))\n"
            "let s = set([1, 2])\ns.add(3)\nprint(s.union([4]), s.intersection([1, 9]))"),
            "A B Ab a ['a', 'b'] 1, true ['a', 'b,c'] 2\n{1, 2, 3, 4} {1}\n")
        self._fails("[3, 1].sort(true)", "no positional", ZdlRuntimeError)
        self._fails("'a'.upper(1)", "takes 0 arguments, got 1", ZdlRuntimeError)

    def test_errors_while_iterating(self):
        self.assertEqual(self._fails("let d = {'a': 1}\nfor k in d:\n    d[k + 'b'] = 1",
                                     "changed size", ZdlRuntimeError).line, 2)
        self._fails("let f = open('" + __file__.replace("\\", "/") + "')\nf.close()\n"
                    "for l in f: pass", "closed file", ZdlRuntimeError)


class V03FeatureTests(unittest.TestCase):
    CTX = ("class K:\n    fn __enter__(self):\n        return 5\n"
           "    fn __exit__(self, tip, mesaj):\n        print('exit', tip, mesaj)\n")

    def _fails(self, source, text, cls=ZdlRuntimeError):
        with self.assertRaises(cls) as ctx:
            run_zdl(source)
        self.assertIn(text, str(ctx.exception))

    def test_with_always_exits(self):
        out = run_zdl(self.CTX + (
            "fn f():\n    with K() as x:\n        return x\n"
            "print(f())\n"
            "for i in 0..3:\n    with K():\n        if i == 0:\n            continue\n"
            "        break\n"
            "try:\n    with K():\n        throw ValueError('v')\ncatch:\n    print('c')\n"))
        self.assertEqual(out, "exit none none\n5\nexit none none\nexit none none\n"
                              "exit ValueError v\nc\n")
        buf = StringIO()
        with redirect_stdout(buf), self.assertRaises(ZdlRuntimeError):
            Evaluator().run(Parser(Lexer(self.CTX + "with K():\n    1 / 0").tokenize())
                            .parse_program())
        self.assertIn("exit ZeroDivisionError division by zero", buf.getvalue())

    def test_with_requires_protocol(self):
        self._fails("with 5 as x:\n    print(x)", "no methods")
        self._fails("class A:\n    fn __enter__(self):\n        print('girdi')\n"
                    "with A():\n    print(1)", "no method '__exit__'")

    def test_with_closes_file(self):
        with tempfile.TemporaryDirectory() as base:
            path = os.path.join(base, "a.txt").replace("\\", "/")
            self._fails(f"let p = '{path}'\nlet f = open(p, 'w')\nwith f:\n    f.write('x')\n"
                        "f.write('y')", "closed file")

    def test_rest_and_spread(self):
        out = run_zdl(
            "fn f(a, *b):\n    return [a, b]\n"
            "class C:\n    fn m(self, *b):\n        return b\n"
            "let g = fn(*x): len(x)\n"
            "print(f(1), f(1, 2, 3), f(*[1, 2], 3), C().m(1, *(2, 3)), g(*0..4))\n"
            "print(1 |> f(*[2, 3]))\n")
        self.assertEqual(out, "[1, []] [1, [2, 3]] [1, [2, 3]] [1, 2, 3] 4\n[1, [2, 3]]\n")
        self._fails("fn f(a, *b):\n    return a\nf()", "at least 1 arguments")
        self._fails("print(*5)", "not iterable")
        self._fails("fn f(*a, b):\n    return a", "Expected RPAREN", ZdlSyntaxError)

    def test_decorators(self):
        out = run_zdl(
            "fn w(tag):\n    return fn(f): fn(*a): [tag, f(*a)]\n"
            "@w('dis')\n@w('ic')\nfn f(x):\n    return x\n"
            "print(f(1))\n"
            "class C:\n"
            "    fn __init__(self):\n        self.v = 7\n"
            "    @w('m')\n    fn m(self, x):\n        return self.v + x\n"
            "    @w('s')\n    static fn s(x):\n        return x\n"
            "    @w('c')\n    class fn c(x):\n        return [cls, x]\n"
            "    @w('c2')\n    pub class fn c2(cls, x):\n        return [cls, x]\n"
            "print(C().m(1), C.s(2), C.c(3), C().c2(4))\n"
            "fn kaydet(k):\n    print('kayıt', k)\n    return k\n"
            "@kaydet\nclass D:\n    let a = 1\n"
            "print(D.a)\n")
        self.assertEqual(out, "['dis', ['ic', 1]]\n['m', 8] ['s', 2] ['c', [<class C>, 3]] "
                              "['c2', [<class C>, 4]]\nkayıt <class D>\n1\n")
        self._fails("@f\nlet x = 1", "followed by 'fn' or 'class'", ZdlSyntaxError)
        self._fails("@5\nfn f():\n    return 1", "name or a call", ZdlSyntaxError)
        self._fails("fn d(f):\n    return 1\nclass A:\n    @d\n    fn m(self):\n"
                    "        return 1", "must return a function")

    def test_multiple_inheritance(self):
        base = ("class A:\n    let k = 'A'\n    fn f(self):\n        return 'A'\n"
                "class B(A):\n    fn g(self):\n        return 1\n"
                "class C(A):\n    let k = 'C'\n    fn f(self):\n        return 'C' + super().f()\n")
        self.assertEqual(run_zdl(base + "class D(B, C):\n    let z = 1\nprint(D().f(), D.k)"),
                         "CA C\n")
        self._fails(base + "class E(A, B):\n    let z = 1", "method resolution order")
        self._fails(base + "class E(A, A):\n    let z = 1", "method resolution order")

    def test_cooperative_init_and_super_in_lambda(self):
        out = run_zdl(
            "class A:\n    fn __init__(self):\n        super().__init__()\n        self.a = 1\n"
            "class B:\n    fn __init__(self):\n        super().__init__()\n        self.b = 2\n"
            "class C(A, B):\n    fn __init__(self):\n        super().__init__()\n"
            "let c = C()\nprint(c.a, c.b)\n"
            "class P:\n    fn f(self, x):\n        return x * 2\n"
            "class Q(P):\n    fn all(self, xs):\n        return map(fn(x): super().f(x), xs)\n"
            "print(Q().all([1, 2]))\n")
        self.assertEqual(out, "1 2\n[2, 4]\n")
        self._fails("super().f()", "super() outside method")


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
        with tempfile.TemporaryDirectory() as base:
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
        with tempfile.TemporaryDirectory() as base:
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
        self.assertEqual(__version__, "0.5.0")
        with open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8") as f:
            self.assertIn("## [0.5.0]", f.read())


if __name__ == "__main__":
    unittest.main()
