"""Yerleşik `math` modülü: Python'un math'i + sayı kuramı, stats, matrix ve calculus."""

import math
import operator

from .evaluator import BuiltinFunction, Module

# Python'daki adıyla aynen sunulanlar
_SAME = """
acos acosh asin asinh atan atan2 atanh ceil comb copysign cos cosh degrees dist erf erfc
exp expm1 fabs factorial floor fmod frexp fsum gamma gcd hypot isfinite isinf isnan isqrt
lcm ldexp lgamma log log10 log1p log2 modf nextafter perm pow radians remainder sin sinh
sqrt tan tanh trunc ulp
""".split()


# ---------- Python 3.10'da olmayanlar ----------

def _cbrt(x):
    if x == 0 or not math.isfinite(x):
        return float(x)
    r = math.copysign(abs(x) ** (1 / 3), x)
    return r - (r - x / (r * r)) / 3  # Newton adımı: cbrt(27) tam 3.0 olsun


def _exp2(x):
    return 2.0 ** x


def _fma(x, y, z):
    if not all(map(math.isfinite, (x, y, z))):
        return x * y + z
    from fractions import Fraction
    return float(Fraction(x) * Fraction(y) + Fraction(z))


def _sumprod(p, q):
    p, q = list(p), list(q)
    if len(p) != len(q):
        raise ValueError("Inputs are not the same length")
    products = [x * y for x, y in zip(p, q)]
    return math.fsum(products) if any(isinstance(x, float) for x in products) else sum(products)


# ---------- sayı kuramı ----------

_SMALL_PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)


def _integer(n, least=None):
    if not isinstance(n, int) or isinstance(n, bool):
        raise TypeError("expected an integer")
    if least is not None and n < least:
        raise ValueError(f"expected an integer >= {least}")
    return n


def _is_prime(n):
    """Miller-Rabin; 3.3e24'e kadar kesin, üstünde yanılma olasılığı 4**-40'tan küçük."""
    if _integer(n) < 2:
        return False
    for p in _SMALL_PRIMES:
        if n % p == 0:
            return n == p
    bases = list(_SMALL_PRIMES)
    if n >= 3317044064679887385961981:
        import random
        rng = random.Random(n)  # kullanıcının random.seed durumuna dokunma
        bases += [rng.randrange(2, n - 1) for _ in range(40)]
    shift = ((n - 1) & -(n - 1)).bit_length() - 1
    for base in bases:
        x = pow(base, (n - 1) >> shift, n)
        if x in (1, n - 1):
            continue
        for _ in range(shift - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def _primes(limit):
    """limit dahil bütün asallar."""
    if _integer(limit) < 2:
        return []
    sieve = bytearray([1]) * (limit + 1)
    sieve[0] = sieve[1] = 0
    for i in range(2, math.isqrt(limit) + 1):
        if sieve[i]:
            sieve[i * i::i] = bytes(len(range(i * i, limit + 1, i)))
    return [i for i, flag in enumerate(sieve) if flag]


def _next_prime(n):
    n = max(_integer(n) + 1, 2)
    while not _is_prime(n):
        n += 1
    return n


def _pollard(n):
    """Bileşik ve tek n için gerçek bir bölen bulur (Pollard rho)."""
    root = math.isqrt(n)
    if root * root == n:
        return root
    c = 1
    while True:
        x = y = 2
        d = 1
        while d == 1:
            x = (x * x + c) % n
            y = (y * y + c) % n
            y = (y * y + c) % n
            d = math.gcd(x - y, n)
        if d != n:
            return d
        c += 1


def _factorize(n):
    _integer(n, 1)
    factors = {}
    pending = [n]
    for p in _SMALL_PRIMES:
        while pending[0] % p == 0:
            pending[0] //= p
            factors[p] = factors.get(p, 0) + 1
    while pending:
        n = pending.pop()
        if n == 1:
            continue
        if _is_prime(n):
            factors[n] = factors.get(n, 0) + 1
        else:
            d = _pollard(n)
            pending += [d, n // d]
    return dict(sorted(factors.items()))


def _divisors(n):
    result = [1]
    for p, count in _factorize(n).items():
        result = [d * p ** k for d in result for k in range(count + 1)]
    return sorted(result)


def _fib(n):
    a, b = 0, 1
    for bit in bin(_integer(n, 0))[2:]:  # ikiye katlama: fib(2k), fib(2k+1)
        a, b = a * (2 * b - a), a * a + b * b
        if bit == "1":
            a, b = b, a + b
    return a


def _digits(n, base=10):
    _integer(n, 0)
    _integer(base, 2)
    result = [n % base]
    while n >= base:
        n //= base
        result.append(n % base)
    return result[::-1]


# ---------- günlük işler ----------

def _clamp(x, low, high):
    if low > high:
        raise ValueError("clamp() needs low <= high")
    return low if x < low else high if x > high else x


def _sign(x):
    return x if x != x else (x > 0) - (x < 0)


def _lerp(a, b, t):
    # İki yarı ayrı: t=0 tam a, t=1 tam b verir
    return a + (b - a) * t if t < 0.5 else b - (b - a) * (1 - t)


def _remap(x, a1, a2, b1, b2):
    if a1 == a2:
        raise ValueError("remap() needs a non-empty source range")
    return _lerp(b1, b2, (x - a1) / (a2 - a1))


# ---------- math.stats ----------

def _statistics(name):
    def call(*args):
        import statistics  # yavaş yüklenir; yalnızca kullanılınca
        return getattr(statistics, name)(*args)
    return call


def _quantile(data, q):
    data = sorted(data)
    if not data:
        raise ValueError("quantile() needs at least one value")
    if not 0 <= q <= 1:
        raise ValueError("quantile() needs 0 <= q <= 1")
    position = (len(data) - 1) * q
    low = math.floor(position)
    return _lerp(data[low], data[math.ceil(position)], position - low)


# ---------- math.matrix ----------

def _number(x):
    if not isinstance(x, (int, float)) or isinstance(x, bool):
        raise TypeError("expected a number")
    return x


def _matrix(m, square=False):
    if not isinstance(m, (list, tuple)) or not m or not all(
            isinstance(row, (list, tuple)) and row for row in m):
        raise TypeError("expected a matrix (non-empty list of rows)")
    if any(len(row) != len(m[0]) for row in m):
        raise ValueError("matrix rows must have equal length")
    if square and len(m) != len(m[0]):
        raise ValueError("expected a square matrix")
    return [[_number(x) for x in row] for row in m]


def _identity(n):
    return [[int(i == j) for j in range(_integer(n, 1))] for i in range(n)]


def _transpose(m):
    return [list(column) for column in zip(*_matrix(m))]


def _matrix_add(a, b):
    a, b = _matrix(a), _matrix(b)
    if (len(a), len(a[0])) != (len(b), len(b[0])):
        raise ValueError("matrices must have the same shape")
    return [[x + y for x, y in zip(r, s)] for r, s in zip(a, b)]


def _matrix_mul(a, b):
    a, b = _matrix(a), _matrix(b)
    if len(a[0]) != len(b):
        raise ValueError(f"cannot multiply {len(a)}x{len(a[0])} by {len(b)}x{len(b[0])}")
    columns = list(zip(*b))
    return [[sum(map(operator.mul, row, column)) for column in columns] for row in a]


def _eliminate(rows, n, tolerance):
    """Yerinde Gauss-Jordan (ilk n sütun). Determinantı döner; tekil ise 0."""
    det = 1
    for i in range(n):
        pivot = max(range(i, n), key=lambda r: abs(rows[r][i]))
        if abs(rows[pivot][i]) <= tolerance:
            return 0
        if pivot != i:
            rows[i], rows[pivot] = rows[pivot], rows[i]
            det = -det
        head = rows[i][i]
        det *= head
        rows[i] = [x / head for x in rows[i]]
        for r in range(n):
            if r != i and rows[r][i]:
                factor = rows[r][i]
                rows[r] = [x - factor * y for x, y in zip(rows[r], rows[i])]
    return det


def _exact(rows):
    """Tam sayılar kesirle, yani yuvarlama hatası olmadan işlenir."""
    if all(isinstance(x, int) for row in rows for x in row):
        from fractions import Fraction
        return [[Fraction(x) for x in row] for row in rows]
    return [[float(x) for x in row] for row in rows]


def _plain(x):
    if isinstance(x, (int, float)):
        return x
    return x.numerator if x.denominator == 1 else float(x)


def _det(m):
    m = _exact(_matrix(m, square=True))
    return _plain(_eliminate(m, len(m), 0))


def _solve_rows(a, right):
    n = len(a)
    rows = _exact([row + extra for row, extra in zip(a, right)])
    # Ondalık sayılarda yuvarlama, tekil matriste sıfır yerine çok küçük pivot bırakır
    exact = not isinstance(rows[0][0], float)
    tolerance = 0 if exact else n * math.ulp(1.0) * max(abs(x) for row in a for x in row)
    if not _eliminate(rows, n, tolerance):
        raise ValueError("matrix is singular")
    return [[_plain(x) for x in row[n:]] for row in rows]


def _inverse(m):
    m = _matrix(m, square=True)
    return _solve_rows(m, _identity(len(m)))


def _solve(a, b):
    a = _matrix(a, square=True)
    if len(b) != len(a):
        raise ValueError("solve() needs one right-hand value per row")
    return [row[0] for row in _solve_rows(a, [[_number(x)] for x in b])]


def _cross(u, v):
    if len(u) != 3 or len(v) != 3:
        raise ValueError("cross() needs two 3-element vectors")
    return [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]


# ---------- math.calculus ----------

def _calculus(ev):
    def evaluate(fn, x):
        y = _number(ev._call_value(fn, [x], None, None))
        if not math.isfinite(y):
            raise ValueError(f"function returned {y} at {x}")
        return y

    def derivative(fn, x):
        h = 1e-3 * max(1.0, abs(x))
        return (8 * (evaluate(fn, x + h) - evaluate(fn, x - h))
                - (evaluate(fn, x + 2 * h) - evaluate(fn, x - 2 * h))) / (12 * h)

    def integrate(fn, a, b):
        """Uyarlamalı Simpson."""
        if not (math.isfinite(a) and math.isfinite(b)):
            raise ValueError("integrate() needs finite limits")
        if a == b:
            return 0.0

        def panel(a, fa, b, fb):
            m = (a + b) / 2
            fm = evaluate(fn, m)
            return a, fa, m, fm, b, fb, (b - a) / 6 * (fa + 4 * fm + fb)

        # Eşit olmayan başlangıç parçaları: periyodik fonksiyonun hep sıfırına denk gelmesin
        points = [a + (b - a) * t for t in (0, 0.11, 0.23, 0.37, 0.5, 0.61, 0.74, 0.88)] + [b]
        values = [evaluate(fn, x) for x in points]
        pending = [panel(*points_) for points_ in
                   zip(points, values, points[1:], values[1:])]
        tolerance = 1e-10 * max(1.0, math.fsum(abs(p[-1]) for p in pending)) / abs(b - a)
        parts, count = [], 0
        while pending:
            count += 1
            if count > 100000:
                raise ValueError("integrate() did not converge")
            a, fa, m, fm, b, fb, whole = pending.pop()
            left, right = panel(a, fa, m, fm), panel(m, fm, b, fb)
            error = left[-1] + right[-1] - whole
            if abs(error) <= 15 * tolerance * abs(b - a) or left[2] in (a, m):
                parts.append(left[-1] + right[-1] + error / 15)
            else:
                pending += [left, right]
        return math.fsum(parts)

    def root(fn, a, b):
        """[a, b] içinde işaret değiştiren fonksiyonun kökü (ikiye bölme)."""
        a, b = float(a), float(b)
        fa, fb = evaluate(fn, a), evaluate(fn, b)
        if fa == 0:
            return a
        if fb == 0:
            return b
        if (fa > 0) == (fb > 0):
            raise ValueError("root() needs opposite signs at the two ends")
        while True:
            m = a / 2 + b / 2
            if m in (a, b):
                return a if abs(fa) < abs(fb) else b
            fm = evaluate(fn, m)
            if fm == 0:
                return m
            if (fm > 0) == (fa > 0):
                a, fa = m, fm
            else:
                b, fb = m, fm

    return {"derivative": derivative, "integrate": integrate, "root": root}


# ---------- kurulum ----------

def _module(name, functions):
    module = Module(name)
    for key, fn in functions.items():
        module.attrs[key] = BuiltinFunction(key, lambda args, fn=fn, **named: fn(*args, **named))
    return module


def install(ev):
    functions = {name: getattr(math, name) for name in _SAME}
    for name, fallback in (("exp2", _exp2), ("fma", _fma), ("sumprod", _sumprod)):
        functions[name] = getattr(math, name, fallback)
    functions.update({
        "isclose": lambda a, b, rel_tol=1e-9, abs_tol=0.0: math.isclose(
            a, b, rel_tol=rel_tol, abs_tol=abs_tol),
        "prod": lambda values, start=1: math.prod(values, start=start),
        "cbrt": _cbrt,  # bazı sistemlerde Python'unki cbrt(27) için 3.0000000000000004 verir
        "abs": abs, "round": round,
        "is_prime": _is_prime, "primes": _primes, "next_prime": _next_prime,
        "factorize": _factorize, "divisors": _divisors, "fib": _fib, "digits": _digits,
        "clamp": _clamp, "sign": _sign, "lerp": _lerp, "remap": _remap,
    })
    module = _module("math", functions)
    for name in ("min", "max"):
        module.attrs[name] = ev.builtin_env.values[name][0]
    module.attrs["isclose"].named = ("rel_tol", "abs_tol")
    module.attrs["prod"].named = ("start",)
    module.attrs.update({
        "pi": math.pi, "e": math.e, "tau": math.tau, "inf": math.inf, "nan": math.nan,
        "phi": (1 + math.sqrt(5)) / 2,
        "stats": _module("math.stats", {
            **{name: _statistics(name) for name in
               ("mean", "median", "mode", "variance", "stdev", "correlation")},
            "quantile": _quantile}),
        "matrix": _module("math.matrix", {
            "identity": _identity, "transpose": _transpose, "add": _matrix_add,
            "mul": _matrix_mul, "det": _det, "inverse": _inverse, "solve": _solve,
            "dot": functions["sumprod"], "cross": _cross}),
        "calculus": _module("math.calculus", _calculus(ev)),
    })
    ev.builtin_env.define("math", module, False)
