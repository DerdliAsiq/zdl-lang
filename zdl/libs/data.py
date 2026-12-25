"""Veri yapısı ve fonksiyon kütüphaneleri."""

import collections
import operator
from itertools import count

from ..runtime import call_method, get_attr, literal, to_string
from . import Native


def _pairs(items):
    """ZDL'de sözlük çiftleri `[anahtar, değer]` listesidir."""
    return [list(pair) for pair in items]


class _Mapping(Native):
    """Python sözlüğü saran sınıfların ortak kısmı."""

    def __getitem__(self, key):
        return self._v[key]

    def __setitem__(self, key, value):
        self._v[key] = value

    def __delitem__(self, key):
        del self._v[key]

    def __contains__(self, key):
        return key in self._v

    def __iter__(self):
        return iter(self._v)

    def __len__(self):
        return len(self._v)

    def __eq__(self, other):
        return self._v == other._v if type(other) is type(self) else NotImplemented

    __hash__ = None

    def keys(self):
        return list(self._v)

    def values(self):
        return list(self._v.values())

    def items(self):
        return _pairs(self._v.items())

    def get(self, key, default=None):
        return self._v.get(key, default)

    def to_dict(self):
        return dict(self._v)

    def __str__(self):
        return f"{type(self).__name__}({literal(dict(self._v))})"


class Counter(_Mapping):
    """Öğeleri sayar; olmayan öğenin sayısı 0'dır."""

    def __init__(self, items=()):
        self._v = collections.Counter(items._v if isinstance(items, Counter) else items)

    def add(self, item, amount=1):
        self._v[item] += amount

    def most_common(self, count=None):
        return _pairs(self._v.most_common(count))

    def total(self):
        return sum(self._v.values())

    def _combine(self, other, op):
        if not isinstance(other, Counter):
            return NotImplemented
        return Counter(op(self._v, other._v))

    def __add__(self, other):
        return self._combine(other, operator.add)

    def __sub__(self, other):
        return self._combine(other, operator.sub)


class DefaultDict(_Mapping):
    """Olmayan anahtar okununca `make()` sonucunu ekleyen sözlük: `DefaultDict(list)`"""

    def __init__(self, make, items=()):
        if not callable(make):
            raise TypeError("DefaultDict() needs a function or type, like list")
        self._v = collections.defaultdict(make, items)


class Queue(Native):
    """İki ucundan da hızlı eklenip çıkarılan kuyruk. `size` dolunca karşı uçtan siler."""

    def __init__(self, items=(), size=None):
        self._v = collections.deque(items, size)

    def add(self, item):
        self._v.append(item)

    def add_first(self, item):
        self._v.appendleft(item)

    def take(self):
        """Baştaki (en eski) öğeyi çıkarır."""
        return self._v.popleft()

    def take_last(self):
        return self._v.pop()

    def rotate(self, steps=1):
        self._v.rotate(steps)

    def clear(self):
        self._v.clear()

    def to_list(self):
        return list(self._v)

    def __getitem__(self, index):
        return self._v[index]

    def __setitem__(self, index, value):
        self._v[index] = value

    def __contains__(self, item):
        return item in self._v

    def __iter__(self):
        return iter(self._v)

    def __len__(self):
        return len(self._v)

    def __eq__(self, other):
        return self._v == other._v if isinstance(other, Queue) else NotImplemented

    __hash__ = None

    def __str__(self):
        return f"Queue({literal(list(self._v))})"


class PriorityQueue(Native):
    """Önceliği en küçük olan önce çıkar; eşitlikte önce eklenen."""

    def __init__(self):
        self._v = []
        self._order = count()

    def add(self, item, priority=None):
        import heapq
        entry = (item if priority is None else priority, next(self._order), item)
        heapq.heappush(self._v, entry)

    def take(self):
        import heapq
        self._check()
        return heapq.heappop(self._v)[2]

    def peek(self):
        self._check()
        return self._v[0][2]

    def _check(self):
        if not self._v:
            raise IndexError("the priority queue is empty")

    def __len__(self):
        return len(self._v)

    def __str__(self):
        return f"PriorityQueue({literal([entry[2] for entry in sorted(self._v)])})"


def containers():  # Python: collections
    return {"Counter": Counter, "DefaultDict": DefaultDict, "Queue": Queue}


def priority():  # Python: heapq
    import heapq
    return {
        "PriorityQueue": PriorityQueue,
        "smallest": lambda items, count, key=None: heapq.nsmallest(count, items, key),
        "largest": lambda items, count, key=None: heapq.nlargest(count, items, key),
    }


def binsearch():  # Python: bisect
    import bisect

    def find(items, value):
        """Sıralı listedeki yeri; yoksa -1."""
        at = bisect.bisect_left(items, value)
        return at if at < len(items) and items[at] == value else -1

    return {
        "find": find,
        "first_place": lambda items, value: bisect.bisect_left(items, value),
        "last_place": lambda items, value: bisect.bisect_right(items, value),
        "insert": lambda items, value: bisect.insort(items, value),
    }


def sequences():  # Python: itertools; sonuçlar listedir
    import itertools

    def chunks(items, size):
        if size < 1:
            raise ValueError("chunk size must be at least 1")
        items = list(items)
        return [items[i:i + size] for i in range(0, len(items), size)]

    def pairs(items):
        items = list(items)
        return _pairs(zip(items, items[1:]))

    def group_by(items, key=None):
        return [[name, list(group)] for name, group in itertools.groupby(items, key)]

    def cycle(items, count):
        return list(itertools.islice(itertools.cycle(items), count))

    return {
        "chain": lambda *lists: list(itertools.chain(*lists)),
        "product": lambda *lists, repeat=1: _pairs(itertools.product(*lists, repeat=repeat)),
        "permutations": lambda items, size=None: _pairs(itertools.permutations(items, size)),
        "combinations": lambda items, size: _pairs(itertools.combinations(items, size)),
        "combinations_with_repeat": lambda items, size: _pairs(
            itertools.combinations_with_replacement(items, size)),
        "accumulate": lambda items, fn=None: list(itertools.accumulate(items, fn)),
        "group_by": group_by, "chunks": chunks, "pairs": pairs, "cycle": cycle,
        "zip_longest": lambda *lists, fill=None: _pairs(
            itertools.zip_longest(*lists, fillvalue=fill)),
        "take_while": lambda test, items: list(itertools.takewhile(test, items)),
        "drop_while": lambda test, items: list(itertools.dropwhile(test, items)),
    }


def functions():  # Python: functools
    import functools

    def partial(fn, *first, **named):
        def partial_call(*args, **kwargs):
            return fn(*first, *args, **{**named, **kwargs})
        return partial_call

    def compose(*steps):
        """compose(f, g)(x) = g(f(x)): soldan sağa, `|>` sırasıyla."""
        def composed(value):
            for step in steps:
                value = step(value)
            return value
        return composed

    def cached(fn):
        """Aynı argümanlarla yeniden çağrılınca sonucu hatırlar."""
        remembered = functools.lru_cache(maxsize=None)(fn)

        def cached_call(*args, **kwargs):
            return remembered(*args, **kwargs)
        return cached_call

    return {"partial": partial, "compose": compose, "cached": cached}


def operators():  # Python: operator
    def item(key):
        def get_item(value):
            return value[key]
        return get_item

    def attribute(name):
        def get_attribute(value):
            return get_attr(value, to_string(name))
        return get_attribute

    def method(name, *args):
        def run_method(value):
            return call_method(value, to_string(name), *args)
        return run_method

    return {
        "add": lambda a, b: a + b, "subtract": lambda a, b: a - b,
        "multiply": lambda a, b: a * b, "divide": lambda a, b: a / b,
        "floor_divide": lambda a, b: a // b, "remainder": lambda a, b: a % b,
        "power": lambda a, b: a ** b, "negate": lambda a: -a,
        "equal": lambda a, b: a == b, "not_equal": lambda a, b: a != b,
        "less": lambda a, b: a < b, "less_equal": lambda a, b: a <= b,
        "greater": lambda a, b: a > b, "greater_equal": lambda a, b: a >= b,
        "contains": lambda items, value: value in items,
        "item": item, "attribute": attribute, "method": method,
    }
