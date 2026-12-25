"""Tarih ve takvim kütüphaneleri."""

import datetime as _dt
import operator

from ..runtime import type_name
from . import Native


def _comparisons(cls):
    """Sarılan `_v` değerlerini karşılaştırır; yalnızca aynı tür nesneler sıralanır."""
    def make(op):
        def compare(self, other):
            return op(self._v, other._v) if type(other) is type(self) else NotImplemented
        return compare

    for name in ("eq", "lt", "le", "gt", "ge"):
        setattr(cls, f"__{name}__", make(getattr(operator, name)))
    cls.__hash__ = lambda self: hash(self._v)
    return cls


def _wrap(value):
    kind = {_dt.datetime: DateTime, _dt.date: Date, _dt.timedelta: Duration}[type(value)]
    result = kind.__new__(kind)
    result._v = value
    return result


def from_python(value):
    """TOML verisindeki tarihleri ZDL nesnelerine, saatleri metne çevirir."""
    if isinstance(value, dict):
        return {k: from_python(v) for k, v in value.items()}
    if isinstance(value, list):
        return [from_python(v) for v in value]
    if isinstance(value, _dt.time):
        return value.isoformat()
    return _wrap(value) if isinstance(value, _dt.date) else value


@_comparisons
class Duration(Native):
    """Süre; tarihe eklenir veya tarihten çıkarılır."""

    def __init__(self, days=0, hours=0, minutes=0, seconds=0, weeks=0):
        self._v = _dt.timedelta(days=days, hours=hours, minutes=minutes, seconds=seconds,
                                weeks=weeks)

    days = property(lambda self: self._v.days)
    total_seconds = property(lambda self: self._v.total_seconds())
    total_hours = property(lambda self: self._v.total_seconds() / 3600)

    def __add__(self, other):
        return _wrap(self._v + other._v) if isinstance(other, _TIMES) else NotImplemented

    def __sub__(self, other):
        return _wrap(self._v - other._v) if isinstance(other, Duration) else NotImplemented

    def __mul__(self, number):
        return _wrap(self._v * number) if isinstance(number, (int, float)) else NotImplemented

    __rmul__ = __mul__

    def __truediv__(self, other):
        if isinstance(other, Duration):
            return self._v / other._v
        return _wrap(self._v / other) if isinstance(other, (int, float)) else NotImplemented

    def __neg__(self):
        return _wrap(-self._v)

    def __abs__(self):
        return _wrap(abs(self._v))

    def __bool__(self):
        return bool(self._v)

    def __str__(self):
        return str(self._v)


class _Day(Native):
    """Date ve DateTime'ın ortak kısmı."""

    year = property(lambda self: self._v.year)
    month = property(lambda self: self._v.month)
    day = property(lambda self: self._v.day)
    weekday = property(lambda self: self._v.isoweekday())  # 1 = pazartesi ... 7 = pazar
    week = property(lambda self: self._v.isocalendar()[1])
    day_of_year = property(lambda self: self._v.timetuple().tm_yday)

    def iso(self):
        return self._v.isoformat()

    def format(self, pattern):
        return self._v.strftime(pattern)

    def __add__(self, other):
        return _wrap(self._v + other._v) if isinstance(other, Duration) else NotImplemented

    def __sub__(self, other):
        if isinstance(other, Duration) or type(other) is type(self):
            return _wrap(self._v - other._v)
        return NotImplemented


@_comparisons
class Date(_Day):
    def __init__(self, year, month, day):
        self._v = _dt.date(year, month, day)

    def replace(self, year=None, month=None, day=None):
        return Date(*(old if new is None else new for old, new in (
            (self.year, year), (self.month, month), (self.day, day))))

    def __str__(self):
        return self._v.isoformat()


@_comparisons
class DateTime(_Day):
    def __init__(self, year, month, day, hour=0, minute=0, second=0, microsecond=0, zone=None):
        self._v = _dt.datetime(year, month, day, hour, minute, second, microsecond, _zone(zone))

    hour = property(lambda self: self._v.hour)
    minute = property(lambda self: self._v.minute)
    second = property(lambda self: self._v.second)
    microsecond = property(lambda self: self._v.microsecond)
    zone = property(lambda self: self._v.tzname())

    def date(self):
        return _wrap(self._v.date())

    def timestamp(self):
        return self._v.timestamp()

    def to_zone(self, zone):
        """Saat dilimi olmayan zaman, bilgisayarın yerel saati sayılır."""
        return _wrap(self._v.astimezone(_zone(zone)))

    def replace(self, year=None, month=None, day=None, hour=None, minute=None, second=None,
                microsecond=None):
        given = {name: value for name, value in locals().items()
                 if name != "self" and value is not None}
        return _wrap(self._v.replace(**given))

    def __str__(self):
        return self._v.isoformat(" ")


_TIMES = (Duration, Date, DateTime)


def _zone(name):
    if name is None:
        return None
    if not isinstance(name, str):
        raise TypeError(f"time zone must be a string, not {type_name(name)}")
    if name.upper() == "UTC":
        return _dt.timezone.utc
    from zoneinfo import ZoneInfo
    try:
        return ZoneInfo(name)
    except (KeyError, OSError):  # Windows'ta saat dilimi verisi olmayabilir
        raise ValueError(f"unknown time zone '{name}' (or no time zone data on this "
                         "computer)") from None


def _now(zone=None):
    return _wrap(_dt.datetime.now(_zone(zone)))


def dates():  # Python: datetime
    def parse(text, format=None):
        if format is not None:
            return _wrap(_dt.datetime.strptime(text, format))
        if len(text) == 10:
            return _wrap(_dt.date.fromisoformat(text))
        if text.endswith("Z"):  # Python 3.10 `Z`yi tanımaz
            text = text[:-1] + "+00:00"
        return _wrap(_dt.datetime.fromisoformat(text))

    return {"Date": Date, "DateTime": DateTime, "Duration": Duration,
            "today": lambda: _wrap(_dt.date.today()), "now": _now, "parse": parse,
            "from_timestamp": lambda seconds, zone=None: _wrap(
                _dt.datetime.fromtimestamp(seconds, _zone(zone)))}


def timezones():  # Python: zoneinfo
    def names():
        from zoneinfo import available_timezones
        return sorted(available_timezones())

    def exists(name):
        try:
            return _zone(name) is not None
        except ValueError:
            return False

    def offset(zone, when=None):
        """UTC'den fark (saat); `when` verilmezse şu an için."""
        moment = _dt.datetime.now() if when is None else when._v.replace(tzinfo=None)
        return moment.replace(tzinfo=_zone(zone)).utcoffset().total_seconds() / 3600

    def convert(moment, zone):
        if not isinstance(moment, DateTime):
            raise TypeError(f"convert() needs a DateTime, not {type_name(moment)}")
        return moment.to_zone(zone)

    return {"names": names, "exists": exists, "now": lambda zone="UTC": _now(zone),
            "offset": offset, "convert": convert}


def calendar():  # Python: calendar
    import calendar as cal
    return {
        "is_leap": lambda year: cal.isleap(year),
        "days_in_month": lambda year, month: cal.monthrange(year, month)[1],
        "weekday": lambda year, month, day: cal.weekday(year, month, day) + 1,
        "weeks": lambda year, month: cal.monthcalendar(year, month),
        "month_text": lambda year, month: cal.month(year, month),
        "year_text": lambda year: cal.calendar(year),
        "month_names": list(cal.month_name)[1:],
        "day_names": list(cal.day_name),
    }
