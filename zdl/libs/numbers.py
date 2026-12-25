"""Sayı kütüphaneleri."""

import operator

from ..runtime import type_name
from . import Native


class Number(Native):
    """Python sayı türünü sarar; tam sayılarla ve kendi türüyle işlem yapar."""

    _plain = (int,)  # işlemde doğrudan kabul edilen türler

    def _of(self, value):
        """Sonuç aynı sayı türündeyse sarar; float gibi başka sonuçları olduğu gibi döner."""
        if type(value) is not type(self._v):
            return value
        result = type(self).__new__(type(self))
        result._v = value
        return result

    def _operand(self, other):
        if type(other) is type(self):
            return other._v
        return other if isinstance(other, self._plain) else None

    def __neg__(self):
        return self._of(-self._v)

    def __abs__(self):
        return self._of(abs(self._v))

    def __int__(self):
        return int(self._v)

    def __float__(self):
        return float(self._v)

    def __bool__(self):
        return bool(self._v)

    def __hash__(self):
        return hash(self._v)

    def __format__(self, spec):
        return format(self._v, spec)

    def __str__(self):
        return str(self._v)


def _operator(name, reverse):
    op = getattr(operator, name)

    def apply(self, other):
        value = self._operand(other)
        if value is None:
            return NotImplemented
        return self._of(op(value, self._v) if reverse else op(self._v, value))
    return apply


for _name in ("add", "sub", "mul", "truediv", "floordiv", "mod", "pow"):
    setattr(Number, f"__{_name}__", _operator(_name, False))
    setattr(Number, f"__r{_name}__", _operator(_name, True))
for _name in ("eq", "lt", "le", "gt", "ge"):
    setattr(Number, f"__{_name}__", _operator(_name, False))


def stats():  # Python: statistics
    import statistics as st

    def linear_fit(x, y):
        """[eğim, sabit]: y = eğim * x + sabit"""
        return list(st.linear_regression(x, y))

    return {
        "mean": lambda data: st.mean(data), "median": lambda data: st.median(data),
        "median_low": lambda data: st.median_low(data),
        "median_high": lambda data: st.median_high(data),
        "mode": lambda data: st.mode(data), "modes": lambda data: st.multimode(data),
        "geometric_mean": lambda data: st.geometric_mean(data),
        "harmonic_mean": lambda data: st.harmonic_mean(data),
        "variance": lambda data: st.variance(data), "stdev": lambda data: st.stdev(data),
        "population_variance": lambda data: st.pvariance(data),
        "population_stdev": lambda data: st.pstdev(data),
        "quantiles": lambda data, parts=4: st.quantiles(data, n=parts),
        "correlation": lambda x, y: st.correlation(x, y),
        "covariance": lambda x, y: st.covariance(x, y), "linear_fit": linear_fit,
    }


def decimals():  # Python: decimal
    import decimal

    class Decimal(Number):
        """Tam ondalık sayı: `Decimal("0.1") + Decimal("0.2")` tam 0.3'tür."""

        def __init__(self, value=0):
            if not isinstance(value, (int, float, str, Decimal)):
                raise TypeError(f"Decimal() needs a number or string, not {type_name(value)}")
            try:  # float, ekranda göründüğü haliyle alınır: Decimal(0.1) 0.1'dir
                self._v = decimal.Decimal(value if isinstance(value, int) else str(value))
            except decimal.InvalidOperation:
                raise ValueError(f"invalid decimal number '{value}'") from None

        def round(self, places=0):
            """Yarımı sıfırdan uzağa yuvarlar: 2.675 → 2.68 (para hesabındaki gibi)."""
            if not self._v.is_finite():
                raise ValueError(f"cannot round {self._v}")
            with decimal.localcontext() as context:
                context.prec = max(context.prec, len(self._v.as_tuple().digits)
                                   + abs(self._v.adjusted()) + abs(places) + 2)
                return self._of(self._v.quantize(decimal.Decimal(1).scaleb(-places),
                                                 decimal.ROUND_HALF_UP))

        def __round__(self, places=None):
            result = self.round(places or 0)
            return int(result._v) if places is None else result

        def sqrt(self):
            return self._of(self._v.sqrt())

    def set_precision(digits):
        decimal.getcontext().prec = digits

    return {"Decimal": Decimal, "set_precision": set_precision}


def fractions():  # Python: fractions
    import fractions as fr

    class Fraction(Number):
        """Kesir: `Fraction(1, 3)` veya `Fraction("1/3")`"""

        def __init__(self, numerator=0, denominator=1):
            top, bottom = (v._v if isinstance(v, Fraction) else v
                           for v in (numerator, denominator))
            if isinstance(top, (str, float)):
                top = fr.Fraction(str(top))
            self._v = fr.Fraction(top, bottom)

        numerator = property(lambda self: self._v.numerator)
        denominator = property(lambda self: self._v.denominator)

        def simplest(self, max_denominator=1000000):
            """Paydası sınırı aşmayan en yakın kesir."""
            return self._of(self._v.limit_denominator(max_denominator))

        def __round__(self, places=None):
            return self._of(round(self._v, places))

    return {"Fraction": Fraction}


def complex():  # Python: cmath
    import builtins
    import cmath

    class Complex(Number):
        """Karmaşık sayı: `Complex(1, 2)` = 1+2j"""

        _plain = (int, float)

        def __init__(self, real=0, imag=0):
            self._v = builtins.complex(real, imag)

        real = property(lambda self: self._v.real)
        imag = property(lambda self: self._v.imag)
        phase = property(lambda self: cmath.phase(self._v))

        def conjugate(self):
            return self._of(self._v.conjugate())

    def function(name):
        def apply(value):
            value = value if isinstance(value, Complex) else Complex(value)
            return value._of(getattr(cmath, name)(value._v))
        return apply

    def from_polar(radius, phase):
        value = cmath.rect(radius, phase)
        return Complex(value.real, value.imag)

    return {"Complex": Complex, "from_polar": from_polar,
            **{name: function(name) for name in ("sqrt", "exp", "log", "sin", "cos", "tan")}}
