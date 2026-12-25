"""Yerleşik `math` modülü: Python ile karşılaştırma, ek fonksiyonlar ve `import`."""

import math
import os
import random
import statistics
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from zdl import mathlib
from zdl.checker import check_source
from zdl.errors import ZdlRuntimeError
from zdl.evaluator import Evaluator, Module
from zdl.lexer import Lexer
from zdl.parser import Parser


def value(expr, **kwargs):
    """ZDL ifadesinin Python değerini döner."""
    ev = Evaluator(source=expr, **kwargs)
    *setup, last = Parser(Lexer(expr).tokenize()).parse_program().stmts
    for stmt in setup:
        ev.exec_stmt(stmt, ev.global_env)
    return ev.eval_expr(last.expr, ev.global_env)


class PythonParityTests(unittest.TestCase):
    ARGS = {
        **{n: ["0.5", "-0.3"] for n in ("acos", "asin", "atanh")},
        **{n: ["0.5", "3", "-2.5"] for n in (
            "asinh", "atan", "ceil", "cos", "cosh", "degrees", "erf", "erfc", "exp", "expm1",
            "fabs", "floor", "frexp", "isfinite", "isinf", "isnan", "modf", "radians", "sin",
            "sinh", "tan", "tanh", "trunc", "ulp", "exp2", "cbrt", "gamma", "lgamma")},
        **{n: ["2", "10.5"] for n in ("acosh", "log", "log10", "log1p", "log2", "sqrt")},
        **{n: ["7.5, 2.0", "-7.5, 2.0"] for n in (
            "atan2", "copysign", "fmod", "remainder", "nextafter", "pow", "hypot")},
        **{n: ["12, 18", "12, 18, 27"] for n in ("gcd", "lcm")},
        "comb": ["10, 3"], "perm": ["10, 3", "5"], "factorial": ["20"], "isqrt": ["99"],
        "ldexp": ["0.5, 4"], "dist": ["[1, 2], [4, 6]"], "fsum": ["[0.1, 0.2, 0.3]"],
        "prod": ["[1, 2, 3.5]"], "sumprod": ["[1, 2], [3, 4]", "[0.5, 2], [3, 4]"],
        "fma": ["2, 3.5, 4", "0.1, 10, -1"], "isclose": ["1, 1.1", "1, 1.0000000000001"],
    }

    def test_every_python_name_exists(self):
        zdl = value("math").attrs
        self.assertEqual({n for n in dir(math) if not n.startswith("_")} - set(zdl), set())
        functions = {n for n in dir(math) if callable(getattr(math, n)) and n[0] != "_"}
        self.assertEqual(functions - set(self.ARGS), set(), "karşılaştırma örneği eksik")

    def test_results_match_python(self):
        for name, cases in self.ARGS.items():
            expected = getattr(math, name, None)
            if expected is None:
                continue  # bu Python sürümünde yok; test_fallbacks denetler
            for args in cases:
                with self.subTest(call=f"{name}({args})"):
                    check = self.assertAlmostEqual if name == "cbrt" else self.assertEqual
                    check(value(f"math.{name}({args})"), eval(f"expected({args})"))
        self.assertTrue(math.isnan(value("math.nan")))

    def test_fallbacks(self):
        rng = random.Random(1)
        xs = [rng.uniform(-1e3, 1e3) for _ in range(200)] + [27.0, -8.0, 1e-300, 1e300]
        for x in xs:
            self.assertTrue(math.isclose(mathlib._cbrt(x) ** 3, x, rel_tol=1e-14), x)
        self.assertEqual([mathlib._cbrt(x) for x in (27, -8, 0, math.inf)], [3, -2, 0, math.inf])
        self.assertEqual([mathlib._cbrt(n ** 3) for n in range(-500, 500)], list(range(-500, 500)))
        self.assertEqual(mathlib._exp2(10), 1024.0)
        self.assertEqual(mathlib._fma(0.1, 10, -1), 5.551115123125783e-17)
        self.assertEqual(mathlib._fma(math.inf, 1, 1), math.inf)
        self.assertEqual(mathlib._sumprod([1, 2], [3, 4]), 11)
        with self.assertRaises(ValueError):
            mathlib._sumprod([1], [1, 2])

    def test_same_names_on_old_python(self):
        old = {n: getattr(math, n) for n in dir(math)
               if n not in ("cbrt", "exp2", "fma", "sumprod")}
        names = set(value("math").attrs)
        with mock.patch.object(mathlib, "math", type("OldMath", (), {
                k: staticmethod(v) if callable(v) else v for k, v in old.items()})):
            self.assertEqual(set(value("math").attrs), names)
            self.assertEqual(value("math.cbrt(27)"), 3.0)

    def test_positional_options(self):
        self.assertTrue(value("math.isclose(100, 101, 0.01)"))
        self.assertTrue(value("math.isclose(0, 0.001, 0, 0.01)"))
        self.assertEqual(value("math.prod([2, 3], 10)"), 60)


class ExtraTests(unittest.TestCase):
    def test_number_theory(self):
        primes = [n for n in range(2000) if n > 1 and all(n % d for d in range(2, n))]
        self.assertEqual(value("math.primes(1999)"), primes)
        self.assertEqual([n for n in range(-5, 2000) if mathlib._is_prime(n)], primes)
        for n, expected in ((3215031751, False), (3825123056546413051, False),
                            (2 ** 61 - 1, True), (2 ** 127 - 1, True), (2 ** 127 + 1, False)):
            self.assertEqual(mathlib._is_prime(n), expected, n)
        for n in list(range(1, 3000)) + [47 ** 4, 1000003 ** 2, 1000003 * 998244353, 2 ** 64 - 1]:
            factors = mathlib._factorize(n)
            self.assertEqual(math.prod(p ** k for p, k in factors.items()), n)
            self.assertTrue(all(map(mathlib._is_prime, factors)))
            self.assertEqual(list(factors), sorted(factors))
        self.assertEqual(value("math.divisors(36)"), [1, 2, 3, 4, 6, 9, 12, 18, 36])
        self.assertEqual([mathlib._next_prime(n) for n in (-3, 2, 13, 89)], [2, 3, 17, 97])
        self.assertEqual([mathlib._fib(n) for n in range(10)], [0, 1, 1, 2, 3, 5, 8, 13, 21, 34])
        self.assertEqual(mathlib._fib(100), 354224848179261915075)
        self.assertEqual([mathlib._digits(n) for n in (0, 7, 1203)], [[0], [7], [1, 2, 0, 3]])

    def test_is_prime_keeps_user_random_state(self):
        self.assertEqual(
            value(f"random.seed(1)\nmath.is_prime({2 ** 127 - 1})\nrandom.random()"),
            value("random.seed(1)\nrandom.random()"))

    def test_everyday(self):
        self.assertEqual(value("[math.min(2, 1), math.max([1, 5]), math.clamp(-1, 0, 9), "
                               "math.sign(-2.5), math.sign(0), math.lerp(0, 10, 0.25), "
                               "math.remap(5, 0, 10, 0, 100)]"), [1, 5, 0, -1, 0, 2.5, 50])
        self.assertEqual((mathlib._lerp(0.1, 0.7, 0), mathlib._lerp(0.1, 0.7, 1)), (0.1, 0.7))
        self.assertAlmostEqual(value("math.phi ** 2 - math.phi"), 1)

    def test_stats(self):
        data = [3, 1, 4, 1, 5, 9, 2, 6]
        for name in ("mean", "median", "mode", "variance", "stdev"):
            self.assertEqual(value(f"math.stats.{name}({data})"), getattr(statistics, name)(data))
        self.assertAlmostEqual(value("math.stats.correlation([1, 2, 3], [2, 4, 6])"), 1)
        self.assertEqual([mathlib._quantile([4, 1, 3, 2], q) for q in (0, 0.5, 1)], [1, 2.5, 4])

    def test_matrix(self):
        self.assertEqual(value("math.matrix.det([[2, 0, 1], [1, 3, 2], [1, 1, 1]])"), 0)
        self.assertEqual(value("math.matrix.det([[0, 1], [1, 0]])"), -1)
        self.assertEqual(value("math.matrix.inverse([[1, 2], [3, 4]])"), [[-2, 1], [1.5, -0.5]])
        self.assertEqual(value("math.matrix.solve([[2, 1], [1, 3]], [5, 10])"), [1, 3])
        self.assertEqual(value("math.matrix.mul([[1, 2, 3]], [[1], [2], [3]])"), [[14]])
        self.assertEqual(value("math.matrix.transpose([[1, 2], [3, 4], [5, 6]])"),
                         [[1, 3, 5], [2, 4, 6]])
        self.assertEqual(value("math.matrix.add([[1]], [[2]])"), [[3]])
        self.assertEqual(value("[math.matrix.dot([1, 2], [3, 4]), "
                               "math.matrix.cross([1, 0, 0], [0, 1, 0])]"), [11, [0, 0, 1]])
        rng = random.Random(2)
        m = [[rng.uniform(-5, 5) for _ in range(6)] for _ in range(6)]
        product = mathlib._matrix_mul(m, mathlib._inverse(m))
        for i in range(6):
            for j in range(6):
                self.assertAlmostEqual(product[i][j], int(i == j), places=9)

    def test_calculus(self):
        for source, expected in (
            ("math.calculus.integrate(math.sin, 0, math.pi)", 2),
            ("math.calculus.integrate(fn(x): math.sin(x) ** 2, 0, 8 * math.pi)", 4 * math.pi),
            ("math.calculus.integrate(fn(x): 1 if x > 0.3 else 0, 0, 1)", 0.7),
            ("math.calculus.integrate(fn(x): x, 2, 0)", -2),
            ("math.calculus.integrate(math.exp, 1, 1)", 0),
            ("math.calculus.derivative(math.exp, 1)", math.e),
            ("math.calculus.derivative(fn(x): x ** 3, 100)", 30000),
            ("math.calculus.root(math.cos, 0, 3)", math.pi / 2),
            ("math.calculus.root(fn(x): x, -1, 2)", 0),
        ):
            with self.subTest(source=source):
                self.assertAlmostEqual(value(source), expected, places=7)
        self.assertEqual(value("math.calculus.root(fn(x): x * x - 2, 0, 2)"), math.sqrt(2))

    def test_errors_are_zdl_errors(self):
        for source in (
            "math.sqrt(-1)", "math.sqrt()", "math.factorial(-1)", "math.factorize(0)",
            "math.is_prime(2.0)", "math.is_prime(true)", "math.fib(-1)", "math.digits(5, 1)",
            "math.min([])", "math.clamp(1, 5, 2)", "math.remap(1, 2, 2, 0, 1)",
            "math.stats.mean([])", "math.stats.stdev([1])", "math.stats.quantile([1], 2)",
            "math.matrix.det([])", "math.matrix.det([[1, 2]])", "math.matrix.det([['a']])",
            "math.matrix.inverse([[1, 2], [2, 4]])", "math.matrix.inverse([[0.1, 0.3], [0.2, 0.6]])",
            "math.matrix.mul([[1, 2]], [[1, 2]])", "math.matrix.solve([[1]], [1, 2])",
            "math.matrix.cross([1], [2])", "math.calculus.root(fn(x): x * x + 1, 0, 1)",
            "math.calculus.integrate(fn(x): 1 / x, 0, 1)", "math.calculus.integrate(5, 0, 1)",
            "math.calculus.integrate(fn(x): x, 0, math.inf)",
            "math.calculus.derivative(fn(x): 'a', 1)", "math.stats.yok([1])",
        ):
            with self.subTest(source=source):
                with self.assertRaises(ZdlRuntimeError):
                    value(source)


class BuiltinImportTests(unittest.TestCase):
    def test_import_forms(self):
        self.assertEqual(value(
            "import math\nimport math\nimport math.stats\nimport os.path\nimport json as j\n"
            "from math import sqrt, max as en\nfrom os.path import basename\n"
            "import math.matrix as mx\n"
            "[sqrt(9), en(1, 2), basename('/a/b'), mx.det([[5]]), j.parse('3'), math.fib(3)]"),
            [3.0, 2, "b", 5, 3, 2])
        for name in ("math", "random", "time", "os", "sys", "json"):
            self.assertIsInstance(value(f"import {name}\n{name}"), Module)
        for source in ("import math.yok", "import math.sqrt", "from math import yok"):
            with self.assertRaises(ZdlRuntimeError):
                value(source + "\n1")

    def test_import_inside_function_and_check(self):
        source = "fn f():\n    import math as m\n    return m.sqrt(4)\nf()"
        self.assertEqual(value(source), 2.0)
        self.assertEqual(check_source("import math\nprint(math.pi)"), [])

    def test_user_file_wins(self):
        with tempfile.TemporaryDirectory() as base:
            with open(os.path.join(base, "random.zd"), "w") as f:
                f.write("let secim = 42\n")
            self.assertEqual(value("from random import secim\nsecim", search_paths=[base]), 42)

    def test_os_functions_are_values(self):
        self.assertEqual(value("let f = os.path.exists\n[f('/yok-boyle'), map(os.path.basename, ['/a'])]"),
                         [False, ["a"]])


if __name__ == "__main__":
    unittest.main()
