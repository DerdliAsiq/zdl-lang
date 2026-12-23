# ZDL v0.2.0 — Geliştirme Planı

> **Hedef:** "Dili gerçek programlar yazmak için tamamla."

**Durum:** ✅ Tamamlandı (v0.2.0)
**Önceki sürüm:** v0.1.0 (yayınlandı)
**Tahmini efor:** ~12.5 oturum
**Hedef çıkış:** v0.2.0 "import + OOP + assert"

---

## İçindekiler

- [Genel Bakış](#genel-bakış)
- [Öncelik Matrisi](#öncelik-matrisi)
- [Faz 11 — Kolay Kazanımlar 2](#faz-11--kolay-kazanımlar-2)
- [Faz 12 — Slice Assignment + Multiple Assignment](#faz-12--slice-assignment--multiple-assignment)
- [Faz 13 — Comprehensions 2.0](#faz-13--comprehensions-20)
- [Faz 14 — Kalıtım + super()](#faz-14--kalıtım--super)
- [Faz 15 — Class-level + Static/Class Method](#faz-15--class-level--staticclass-method)
- [Faz 16 — Property Getter/Setter](#faz-16--property-gettersetter)
- [Faz 17 — import / Modül Sistemi](#faz-17--import--modül-sistemi)
- [Faz 18 — Dosya I/O + os/sys/json](#faz-18--dosya-io--ossysjson)
- [Faz 19 — Hata Mesajları 2.0 + assert](#faz-19--hata-mesajları-20--assert)
- [Faz 20 — Release + Dokümantasyon](#faz-20--release--dokümantasyon)
- [Teknik Riskler](#teknik-riskler)
- [Test Stratejisi](#test-stratejisi)
- [Breaking Changes](#breaking-changes)
- [v0.1.0'dan Geçiş](#v010dan-geçiş)
- [Release Checklist](#release-checklist)

---

## Genel Bakış

### v0.1.0'dan Farkımız

v0.1.0 **"dil öğrenilebilir"** hedefini karşıladı. v0.2.0 **"dille bir şey yapılabilir"** hedefini karşılayacak.

| Yetenek | v0.1.0 | v0.2.0 |
|---------|--------|--------|
| Kendi kodunu modüle ayırma | ❌ | ✅ `import` |
| Kalıtım | ❌ | ✅ `class B(A):` |
| Dosya okuma/yazma | ❌ | ✅ `open()`, `os`, `sys` |
| JSON parse/serialize | ❌ | ✅ `json` |
| Dict comprehension | ❌ | ✅ |
| Slice assignment | ❌ | ✅ |
| Multiple assignment | ❌ | ✅ |
| `assert` | ❌ | ✅ |
| Class-level değişkenler | ❌ | ✅ |
| Property getter/setter | ❌ | ✅ |

### Motivasyon

v0.1.0 sonrası bir öğrencinin **gerçek program** yazabilmesi için:

1. **Kod organizasyonu** — tek dosya sınırı kalkmalı (`import`)
2. **Veri saklama** — kalıcı dosya (`open`, `json`)
3. **Sistem entegrasyonu** — argüman, env, dosya sistemi (`os`, `sys`)
4. **Dil olgunluğu** — kalıtım, property, class-level (OOP tamamlanması)

### Felsefe Değişmez

- **Açıklık** — `let`/`var` hâlâ merkezde
- **Dikgenlik** — pipe, range, match bozulmaz
- **Kademeli karmaşıklık** — yeni özellikler opsiyonel

---

## Öncelik Matrisi

| Faz | Özellik | Değer | Zorluk | Risk | Sıra |
|-----|---------|-------|--------|------|------|
| 11 | `assert`, `in` operatörü genişletme | ⭐⭐ | ⭐ | Düşük | 1 |
| 12 | Slice assign + multi-assign | ⭐⭐⭐ | ⭐⭐ | Düşük | 2 |
| 13 | Dict + nested comprehension | ⭐⭐⭐ | ⭐⭐⭐ | Orta | 3 |
| 14 | Kalıtım + `super()` | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | Orta | 4 |
| 15 | Class-level + static/class method | ⭐⭐⭐ | ⭐⭐⭐ | Düşük | 5 |
| 16 | Property getter/setter | ⭐⭐⭐ | ⭐⭐⭐⭐ | Orta | 6 |
| 17 | `import` / modül sistemi | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | Yüksek | 7 |
| 18 | Dosya I/O + stdlib | ⭐⭐⭐⭐⭐ | ⭐⭐ | Düşük | 8 |
| 19 | Hata mesajları + `assert` | ⭐⭐⭐⭐ | ⭐⭐ | Düşük | 9 |
| 20 | Release + docs | ⭐⭐⭐ | ⭐ | Yok | 10 |

**Toplam efor:** ~12.5 oturum

---

## Faz 11 — Kolay Kazanımlar 2

**Hedef:** Küçük ama görünür 4 özellik — hızlı kazanç.

### Özellikler

| # | Özellik | Sözdizimi | Örnek |
|---|---------|-----------|-------|
| 1 | `assert` | `assert koşul` / `assert koşul, "mesaj"` | `assert x > 0, "pozitif olmalı"` |
| 2 | `in` range genişletme | `x in a..b` | `5 in 0..10` ✅ (zaten var) |
| 3 | `+=` string/list | `s += "x"`, `lst += [1]` | zaten çalışıyor |
| 4 | `not` önceliği düzeltme | `not a == b` → `not (a == b)` | Python uyumu |

### Teknik Detaylar

**`assert` — Yeni AST node**

```python
# ast_nodes.py
@dataclass
class AssertStmt(Node):
    cond: Node = None
    message: Optional[Node] = None
```

**Parser:**

```python
# parse_stmt — ASSERT dispatch
if tok.type == TokenType.ASSERT:
    return self.parse_assert()

def parse_assert(self):
    tok = self.expect(TokenType.ASSERT)
    cond = self.parse_expr()
    message = None
    if self.match(TokenType.COMMA):
        message = self.parse_expr()
    return ast.AssertStmt(cond=cond, message=message,
                          line=tok.line, col=tok.col)
```

**Token:** `assert` yeni keyword (`tokens.py`).

**Evaluator:**

```python
elif isinstance(stmt, ast.AssertStmt):
    if not self._truthy(self.eval_expr(stmt.cond, env)):
        msg = "assertion failed"
        if stmt.message:
            msg = self._to_string(self.eval_expr(stmt.message, env))
        raise ZdlThrowable("AssertionError", msg)
```

`assert` **`ZdlThrowable`** fırlatır → `catch` yakalanabilir (Python'un `AssertionError`'ı gibi).

### Test Senaryoları

```zdl
# Temel
assert 1 + 1 == 2
assert true

# Mesajla
assert 5 > 3, "5 büyük olmalı"

# Başarısız — yakalanabilir
try:
    assert false, "bu başarısız"
catch AssertionError as e:
    print("assert: {e}")

# Pipe + assert
fn pozitif(n):
    assert n > 0, "negatif olamaz"
    return n

print(pozitif(5))    # → 5
try:
    pozitif(-1)
catch AssertionError as e:
    print(e)         # → negatif olamaz
```

### Efor: 0.5 oturum

---

## Faz 12 — Slice Assignment + Multiple Assignment

**Hedef:** Python'un iki önemli atama sözdizimi.

### 1. Slice Assignment

```zdl
var lst = [1, 2, 3, 4, 5]
lst[1:4] = [20, 30, 40]    # → [1, 20, 30, 40, 5]
lst[0:2] = [100]            # → [100, 30, 40, 5]
lst[::2] = [9, 9, 9]        # → [9, 30, 9, 40, 9]
```

### 2. Multiple Assignment

```zdl
let a, b = 1, 2          # a=1, b=2
let x, y, z = 1, 2, 3

var p, q = 10, 20
p, q = q, p              # swap!

# Tuple destructuring
let (first, second) = (10, 20)
let [f, s] = [10, 20]

# Nested
let (a, (b, c)) = (1, (2, 3))
```

### Teknik Detaylar

**AST:**

```python
@dataclass
class SliceAssignStmt(Node):
    target: Node = None
    slice: Node = None
    value: Node = None

@dataclass
class MultiAssignStmt(Node):
    targets: list = field(default_factory=list)
    value: Node = None

@dataclass
class DestructureAssignStmt(Node):
    targets: list = field(default_factory=list)  # target Node listesi
    value: Node = None
```

**Parser stratejisi:**

`parse_stmt` başında `IDENT ,` pattern'i (virgülle ayrılmış hedefler) ile başlayan satırı `MultiAssignStmt` olarak yorumla. `x = 5` ile `a, b = 1, 2` ayrımı:

```python
# a, b = 1, 2
# peek(0)=IDENT, peek(1)=COMMA → multi-assign
```

**Değer tarafı tuple:**

`a, b = 1, 2` → sağ taraf `TupleLit([1, 2])`. Zaten tuple literal var.

**Destructuring evaluator:**

```python
def _destructure(self, targets, value, env):
    if len(targets) != len(value):
        raise ZdlRuntimeError(
            f"cannot unpack {len(value)} values into {len(targets)} targets"
        )
    for target, v in zip(targets, value):
        if isinstance(target, ast.Ident):
            env.define(target.name, v, mutable=...)
        elif isinstance(target, ast.TupleLit):
            self._destructure(target.elements, v, env)
        ...
```

**Slice assign evaluator:**

```python
elif isinstance(stmt, ast.SliceAssignStmt):
    target = self.eval_expr(stmt.target, env)
    slice_obj = self.eval_expr(stmt.slice, env)
    value = self.eval_expr(stmt.value, env)
    try:
        target[slice_obj] = value
    except (TypeError, ValueError) as e:
        raise ZdlRuntimeError(f"{type(e).__name__}: {e}")
```

**Lexer/parser uyumu:** `let a, b = 1, 2` — `let` fast path'i `IDENT` bekliyor. Virgül sonrası ikinci `IDENT`'i de kabul etmeli.

### Test Senaryoları

```zdl
# Slice assignment
var lst = [1, 2, 3, 4, 5]
lst[1:4] = [20, 30, 40]
print(lst)              # → [1, 20, 30, 40, 5]

lst[1:3] = [99]         # 2 elemanı 1 elemanla değiştir
print(lst)              # → [1, 99, 40, 5]

lst[1:1] = [50, 60]     # araya ekleme (0 uzunluklu slice)
print(lst)              # → [1, 50, 60, 99, 40, 5]

# Multiple assignment
let a, b = 1, 2
print(a, b)             # → 1 2

var p, q = 10, 20
p, q = q, p             # swap
print(p, q)             # → 20 10

# Destructure
let (x, y) = (10, 20)
print(x, y)             # → 10 20

let (first, rest) = ([1, 2, 3], "son")
print(first, rest)      # → [1, 2, 3] son

# Hata — boyut uyuşmazlığı
try:
    let a, b = 1, 2, 3
catch:
    print("hata")
```

### Dikkat

- **`var` ile destructure:** `var a, b = 1, 2` — ikisi de mutable
- **`let` ile destructure:** her ikisi de immutable
- **Karışık:** `let a, var b = 1, 2` — sözdizimi? **Desteklenmeyecek** (karmaşa)
- **Slice assign sadece list** — string immutable (hata)
- **Slice step ≠ 1** → `lst[::2] = [...]` Python'da sınırlı — **v0.2'de sadece step=1 ve None desteklenir**

### Efor: 1 oturum

---

## Faz 13 — Comprehensions 2.0

**Hedef:** Dict comprehension + nested comprehension.

### 1. Dict Comprehension

```zdl
let squares = {x: x*x for x in 0..5}
# → {0: 0, 1: 1, 2: 4, 3: 9, 4: 16}

let filtered = {k: v for k, v in {"a": 1, "b": 2, "c": 3}.items() if v > 1}
# → {"b": 2, "c": 3}
```

### 2. Nested List Comprehension

```zdl
# Matris
let mat = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
let flat = [x for row in mat for x in row]
# → [1, 2, 3, 4, 5, 6, 7, 8, 9]

# Çift döngü
let pairs = [(i, j) for i in 0..3 for j in 0..3 if i != j]
# → [(0,1), (0,2), (1,0), (1,2), (2,0), (2,1)]
```

### Teknik Detaylar

**AST değişikliği:**

```python
@dataclass
class ListComp(Node):
    element: Node = None
    # YENİ: birden fazla for-in
    clauses: list = field(default_factory=list)
    # her clause: (var, iterable, cond) veya nested
    # Basitleştirme: list of ComprehensionClause
    cond: Optional[Node] = None  # geriye uyum

@dataclass
class ComprehensionClause(Node):
    var: str = ""
    iterable: Node = None
    cond: Optional[Node] = None

@dataclass
class DictComp(Node):
    key: Node = None
    value: Node = None
    clauses: list = field(default_factory=list)
```

**Parser:**

```python
def parse_list_literal(self):
    # ... ilk ifade parse ...
    if self.check(TokenType.FOR):
        clauses = []
        while self.check(TokenType.FOR):
            self.advance()
            var_tok = self.expect(TokenType.IDENT)
            self.expect(TokenType.IN)
            iterable = self.parse_or()
            cond = None
            if self.check(TokenType.IF):
                self.advance()
                cond = self.parse_or()
            clauses.append(ast.ComprehensionClause(
                var=var_tok.value, iterable=iterable, cond=cond
            ))
        # ...
```

**Dict comprehension parse:**

`{` görüp parse ederken: `k : v for ...` mı yoksa `k : v, ...` (dict literal) mı? Lookahead gerekli:

```python
def parse_dict_literal(self):
    # { parse
    key = self.parse_expr()
    self.expect(TokenType.COLON)
    value = self.parse_expr()
    if self.check(TokenType.FOR):
        # DictComp
        clauses = self._parse_comp_clauses()
        self.expect(TokenType.RBRACE)
        return ast.DictComp(key=key, value=value, clauses=clauses)
    # Dict literal devam
    entries = [(key, value)]
    while self.match(TokenType.COMMA):
        ...
```

**Evaluator:**

```python
def _eval_comprehension(self, clauses, env):
    """Recursive generator"""
    if not clauses:
        yield env
        return
    clause = clauses[0]
    iterable = self.eval_expr(clause.iterable, env)
    for item in iterable:
        sub_env = Environment(parent=env)
        sub_env.define(clause.var, item, mutable=True)
        if clause.cond is None or self._truthy(self.eval_expr(clause.cond, sub_env)):
            yield from self._eval_comprehension(clauses[1:], sub_env)

# ListComp
if isinstance(expr, ast.ListComp):
    return [self.eval_expr(expr.element, e)
            for e in self._eval_comprehension(expr.clauses, env)]

# DictComp
if isinstance(expr, ast.DictComp):
    return {self.eval_expr(expr.key, e): self.eval_expr(expr.value, e)
            for e in self._eval_comprehension(expr.clauses, env)}
```

### Test Senaryoları

```zdl
# Dict comp
let sq = {x: x*x for x in 0..5}
print(sq)               # → {0: 0, 1: 1, 2: 4, 3: 9, 4: 16}

let freq = {c: 0 for c in "abc"}
print(freq)             # → {"a": 0, "b": 0, "c": 0}

# Nested list comp
let pairs = [(i, j) for i in 0..3 for j in 0..3 if i != j]
print(pairs)

# Matrix flatten
let mat = [[1, 2], [3, 4], [5, 6]]
let flat = [x for row in mat for x in row]
print(flat)             # → [1, 2, 3, 4, 5, 6]

# Filtered dict comp
let d = {"a": 1, "b": 2, "c": 3, "d": 4}
let even = {k: v for k, v in d.items() if v % 2 == 0}
print(even)             # → {"b": 2, "d": 4}
```

### Bilinen Sınırlamalar

- **`if` cümleciği** — sadece son for'un sonunda
- **`for x in a for y in b`** — desteklenir
- **Tuple destructuring** — `for k, v in d.items()` — çalışır çünkü `k, v` tuple destructure
- **`else` clause** — yok (Python'da da yok)

### Efor: 1.5 oturum

---

## Faz 14 — Kalıtım + super()

**Hedef:** `class B(A):` ve `super()` — OOP'yi tamamla.

### Sözdizimi

```zdl
class Hayvan:
    fn __init__(self, ad):
        self.ad = ad
    fn ses(self):
        return "..."
    fn __str__(self):
        return "Hayvan({self.ad})"

class Kedi(Hayvan):
    fn __init__(self, ad, renk):
        super().__init__(ad)
        self.renk = renk
    fn ses(self):
        return "miyav"
    fn __str__(self):
        return "Kedi({self.ad}, {self.renk})"

let k = Kedi("Pamuk", "beyaz")
print(k.ad)         # → Pamuk  (kalıtım)
print(k.ses())      # → miyav  (override)
print(k)            # → Kedi(Pamuk, beyaz)
```

### Teknik Detaylar

**AST:**

```python
@dataclass
class ClassDef(Node):
    name: str = ""
    bases: list = field(default_factory=list)  # YENİ: base class isimleri
    body: list = field(default_factory=list)

@dataclass
class SuperCall(Node):
    args: list = field(default_factory=list)
```

**Parser:**

```python
def parse_class(self):
    tok = self.expect(TokenType.CLASS)
    name_tok = self.expect(TokenType.IDENT)
    bases = []
    if self.match(TokenType.LPAREN):
        if not self.check(TokenType.RPAREN):
            bases.append(self.expect(TokenType.IDENT).value)
            while self.match(TokenType.COMMA):
                bases.append(self.expect(TokenType.IDENT).value)
        self.expect(TokenType.RPAREN)
    self.expect(TokenType.COLON)
    body = self.parse_block()
    return ast.ClassDef(name=name_tok.value, bases=bases, body=body, ...)
```

**Evaluator — Class:**

```python
class Class:
    def __init__(self, name, bases, body, closure):
        self.name = name
        self.bases = bases  # List[Class]
        self.closure = closure
        self.methods = {}
        self._linearize()  # MRO hesapla
        ...
    
    def _linearize(self):
        """C3 linearization (basitleştirilmiş)"""
        # Tek kalıtım için basit: [self] + bases[0].mro + ...
        if not self.bases:
            self.mro = [self]
        else:
            self.mro = [self]
            for base in self.bases:
                for cls in base.mro:
                    if cls not in self.mro:
                        self.mro.append(cls)
    
    def lookup_method(self, name):
        for cls in self.mro:
            if name in cls.methods:
                return cls.methods[name]
        return None
```

**`super()` — Runtime binding:**

`super()` çağrısı **çalışma zamanında** mevcut sınıfı ve instance'ı bilmeli. Bu, `self` benzeri bir implicit context gerektirir.

Yaklaşım: `super()` metod çağrısı sırasında `Call` node'unu `SuperCall`'a dönüştürmek yerine, `_invoke_method` içinde `super` sembolünü special olarak ele almak.

**Basit yaklaşım (önerilen):**

```python
# Evaluator
class Super:
    def __init__(self, instance, current_class):
        self.instance = instance
        self.current_class = current_class
        # current_class.mro'da kendisinden sonrasını al
        idx = current_class.mro.index(current_class)
        self.remaining = current_class.mro[idx + 1:]

def _invoke_method(self, target, name, args, line, col):
    # ...
    if isinstance(target, Instance):
        method = target.cls.lookup_method(name)
        if method is None:
            raise ZdlRuntimeError(f"'{target.cls.name}' has no method '{name}'")
        return self._call_function(method, [target] + args, line, col)

# super().method(args)
# super() çağrısı bir Super objesi döner
# Super objesinin .method() → MRO'daki sonraki sınıfın metodu
```

**Püf nokta:** `super()` çağrısı hangi sınıfın içinde olduğunu bilmeli. Bu **statik** bir bilgi — `FnDef` node'una `defining_class` alanı eklenebilir. Ya da daha basit: `super()` `MethodCall` içinde special olarak işlenir.

**Öneri:** v0.2.0'da **tek kalıtım** (single inheritance) ile başla, çoklu kalıtım v0.3'e. Bu `super()`'u basitleştirir:

```python
def _eval_super_call(self, expr, env, current_class):
    # current_class: bulunduğumuz sınıf (FnDef içinde biliyoruz)
    # self: env'den al (parametre olarak geçirilmiş)
    instance = env.get("self")
    # current_class.bases[0] = parent
    parent = current_class.bases[0]
    return BoundMethod(instance, parent, name)
```

**Alternatif — `super()` düz function call:**

`super()` bir function döndürür. `super().method(args)` — `.method` bir MethodCall. `super()` sonrası `.` bir `Attr` mı `MethodCall` mı?

**Daha temiz:** `super()` bir `Super` objesi döner. `Super.method(args)` → MRO'daki sonraki sınıfın methodu.

```python
class Super:
    def __init__(self, instance, start_after):
        self.instance = instance
        self.start_after = start_after  # Class
        self.remaining = start_after.mro[1:]  # sonraki sınıflar

# Super'da Attr access → parent method döndür
# Super.method(args) → MethodCall
```

`_invoke_method` içinde:

```python
if isinstance(target, Super):
    for cls in target.remaining:
        if name in cls.methods:
            method = cls.methods[name]
            return self._call_function(method, [target.instance] + args, line, col)
    raise ZdlRuntimeError(f"super() has no method '{name}'")
```

`super()` **hangi sınıfta çağrıldığını** bilmeli. Bu bilgi `Function` objesine eklenebilir:

```python
class Function:
    def __init__(self, name, params, body, closure, defining_class=None):
        self.defining_class = defining_class  # YENİ
        ...

# Function çağrısı sırasında
# env'de "_defining_class" ve "self" özel değişken olarak geçir
```

**En basit yol:** `super()` bir `BuiltinFunction` değil, **özel bir AST node** olarak işlenir:

```python
@dataclass
class SuperExpr(Node):
    pass  # super() — argümansız
```

`eval_expr` içinde:

```python
if isinstance(expr, ast.SuperExpr):
    # çağrı bağlamında current_class'ı bul
    # Function'ın defining_class'ı veya en üst sınıf
    instance = env.get("self")
    current_class = self._current_class_stack[-1]
    return Super(instance, current_class)
```

`_call_function` içinde `self._current_class_stack.push(fn.defining_class)` / `pop()` — basit stack yönetimi.

### Alternatif (Daha Basit — Önerilen)

**`super()` bir MethodCall olarak parse et, evaluator'da özel ele al:**

```zdl
super().__init__(ad)      # parser: MethodCall(target=SuperExpr, name="__init__")
super().ses()              # parser: MethodCall(target=SuperExpr, name="ses")
```

Evaluator `_invoke_method`:

```python
if isinstance(target, Super):
    for cls in target.cls.mro:
        if cls is target.cls:  # kendisini atla
            continue
        if name in cls.methods:
            return self._call_function(cls.methods[name],
                                      [target.instance] + args)
    raise ZdlRuntimeError(f"super has no method '{name}'")
```

### Çoklu Kalıtım — v0.3'e Ertelendi

**Neden?** C3 linearization + diamond problem + MRO hesaplama karmaşıklığı. `class C(A, B):` sözdizimi parse edilse bile evaluator karmaşıklaşır.

**v0.2.0'da:** `class B(A):` — **tek kalıtım** çalışır. `class C(A, B):` **hata verir**: `"multiple inheritance not supported in v0.2, single base only"`.

**v0.3.0'da:** çoklu kalıtım + MRO.

### Test Senaryoları

```zdl
# Temel kalıtım
class Hayvan:
    fn __init__(self, ad):
        self.ad = ad
    fn ses(self):
        return "..."

class Kopek(Hayvan):
    fn ses(self):
        return "hav hav"

let k = Kopek("Karabaş")
print(k.ad)         # → Karabaş
print(k.ses())      # → hav hav

# super() çağrısı
class Kedi(Hayvan):
    fn __init__(self, ad, renk):
        super().__init__(ad)
        self.renk = renk
    fn __str__(self):
        return "Kedi({self.ad}, {self.renk})"

let kedi = Kedi("Pamuk", "beyaz")
print(kedi)         # → Kedi(Pamuk, beyaz)
print(kedi.ses())   # → "..." (parent method)

# Override + parent method
class Yunus(Hayvan):
    fn ses(self):
        return super().ses() + " ve yüzüyorum"

let y = Yunus("Flipper")
print(y.ses())      # → "... ve yüzüyorum"
```

### Bilinen Sınırlamalar (v0.2)

- **Çoklu kalıtım yok** — `class C(A, B)` hata
- **`super()` argümansız** — Python gibi `super(Foo, self)` yazılamaz
- **Diamond problem** — yok (tek kalıtım)
- **`isinstance`/`issubclass`** — v0.3'te (opsiyonel)
- **Abstract class** — yok

### Efor: 1.5 oturum

---

## Faz 15 — Class-level + Static/Class Method

**Hedef:** Sınıf seviyesinde sabit/değişken + `@staticmethod`/`@classmethod` benzeri.

### 1. Class-level Sabitler

```zdl
class Daire:
    let pi = 3.14159
    
    fn __init__(self, r):
        self.r = r
    fn alan(self):
        return Daire.pi * self.r * self.r

print(Daire.pi)      # → 3.14159
let d = Daire(5)
print(d.alan())      # → 78.53975
```

**`let` ile class-level** — immutable sınıf sabitleri. `var` da olur (mutable class attribute, nadiren lazım).

### 2. Static Method

```zdl
class Math:
    pub fn kare(n):
        return n * n

print(Math.kare(5))    # → 25
```

**`self` parametresi yok.** Sadece çağrı için.

**`pub` prefix** (opsiyonel, v0.2'de parser'da kabul edilir, semantic yok — v0.3 visibility için).

### 3. Class Method

```zdl
class Kisi:
    fn __init__(self, ad):
        self.ad = ad
    class_fn from_upper(name):     # ya da @classmethod alternatifi
        return Kisi(name.upper())

let k = Kisi.from_upper("ali")
print(k.ad)    # → ALI
```

**Ya da `@` sözdizimi (Python-benzeri):**

```zdl
class Kisi:
    fn __init__(self, ad):
        self.ad = ad
    @staticmethod
    fn kare(n):
        return n * n
    @classmethod
    fn from_upper(cls, name):
        return cls(name.upper())
```

### Karar: `@` Decorator veya Keyword?

**Opsiyon A — `@staticmethod`/`@classmethod` (Python-benzeri):**
- ✅ Python'a yakın
- ❌ Yeni sözdizimi (decorator)
- ❌ Parser karmaşıklığı

**Opsiyon B — `static fn` / `class fn` (keyword):**
- ✅ Daha açık
- ✅ Parser basit
- ❌ Python'dan farklı

**Öneri:** **Opsiyon B** — `static fn` ve `class fn`. Daha ZDL'ye uygun, Python'dan farklılık zaten ZDL'nin DNA'sında. `@` decorator genel olarak v0.3'te.

```zdl
class Math:
    static fn kare(n):
        return n * n

class Kisi:
    fn __init__(self, ad):
        self.ad = ad
    class fn from_upper(name):
        return Kisi(name.upper())
```

**`static fn`:**
- `self` yok, `cls` yok
- `Math.kare(5)` ile çağrılır
- Instance'tan da: `m.kare(5)` çalışır

**`class fn`:**
- İlk parametre `cls` (sınıf objesi)
- `Kisi.from_upper("ali")` çağrılır → `cls=Kisi`
- Instance'tan da çalışır

### Teknik Detaylar

**AST:**

```python
@dataclass
class FnDef(Node):
    name: str = ""
    params: list = field(default_factory=list)
    body: list = field(default_factory=list)
    static: bool = False        # YENİ
    classmethod: bool = False   # YENİ
```

**Parser:**

```python
def parse_stmt(self):
    # ...
    if tok.type == TokenType.STATIC:
        self.advance()
        fn = self.parse_fn_def()
        fn.static = True
        return fn
    if tok.type == TokenType.CLASS and self.peek(1).type == TokenType.FN:
        self.advance()
        fn = self.parse_fn_def()
        fn.classmethod = True
        return fn
    # ...
```

⚠️ `class` keyword'ü hem `class Foo:` hem `class fn bar():` için. `peek(1)` ile ayır: `FN` ise classmethod, değilse sınıf tanımı.

**`static` yeni keyword** (`tokens.py`).

**Class-level `let`/`var`:**

```python
class Class:
    def __init__(self, name, bases, body, closure):
        self.name = name
        self.methods = {}
        self.attrs = {}       # YENİ: class-level değerler
        for stmt in body:
            if isinstance(stmt, ast.FnDef):
                method = Function(stmt.name, stmt.params, stmt.body, closure,
                                  defining_class=self,
                                  static=stmt.static,
                                  classmethod=stmt.classmethod)
                self.methods[stmt.name] = method
            elif isinstance(stmt, ast.LetStmt):
                self.attrs[stmt.name] = [self.eval_expr(...), False]
            elif isinstance(stmt, ast.VarStmt):
                self.attrs[stmt.name] = [self.eval_expr(...), True]
            else:
                raise ZdlRuntimeError(f"only methods, let, var allowed in class body")
```

**Attribute erişimi — Class level:**

```python
# Daire.pi
if isinstance(target, Class):
    if expr.name in target.attrs:
        return target.attrs[expr.name][0]
    if expr.name in target.methods:
        method = target.methods[expr.name]
        if method.static or method.classmethod:
            return BoundMethod(target, method)  # sınıf için
        raise ZdlRuntimeError("unbound method — use instance")
```

**Static/Class method çağrısı:**

```python
def _invoke_method(self, target, name, args, line, col):
    # ... mevcut kod ...
    if isinstance(target, Class):
        if name not in target.methods:
            if name in target.attrs:
                raise ZdlRuntimeError(f"'{name}' is not callable")
            raise ZdlRuntimeError(f"'{target.name}' has no method '{name}'")
        method = target.methods[name]
        if method.static:
            return self._call_function(method, args, line, col)  # self yok
        if method.classmethod:
            return self._call_function(method, [target] + args, line, col)  # cls=target
        raise ZdlRuntimeError(f"'{name}' is instance method, use with instance")
    
    # Instance üzerinden çağrı
    if isinstance(target, Instance):
        method = target.cls.lookup_method(name)
        if method.static:
            return self._call_function(method, args, line, col)
        if method.classmethod:
            return self._call_function(method, [target.cls] + args, line, col)
        return self._call_function(method, [target] + args, line, col)
```

### Test Senaryoları

```zdl
# Class-level
class Daire:
    let pi = 3.14159
    fn __init__(self, r):
        self.r = r
    fn alan(self):
        return Daire.pi * self.r * self.r

print(Daire.pi)      # → 3.14159
print(Daire(5).alan())  # → 78.53975

# Static method
class Math:
    static fn kare(n):
        return n * n
    static fn topla(a, b):
        return a + b

print(Math.kare(5))         # → 25
print(Math.topla(3, 4))     # → 7

# Instance'tan da çağrılır
class A:
    static fn merhaba():
        return "hi"
let a = A()
print(a.merhaba())    # → hi

# Class method
class Kisi:
    fn __init__(self, ad):
        self.ad = ad
    class fn from_upper(name):
        return Kisi(name.upper())
    fn __str__(self):
        return "Kisi({self.ad})"

let k = Kisi.from_upper("ali")
print(k)    # → Kisi(ALI)

# Karıştırma
class Utils:
    let VERSION = "0.2.0"
    static fn info():
        return "ZDL {Utils.VERSION}"
print(Utils.info())    # → ZDL 0.2.0
```

### Sınırlamalar

- **Decorator yok** — `@staticmethod` parse edilmez
- **Property yok** — Faz 16'da
- **`__init__` static olamaz** — hata
- **`__str__` static olamaz** — hata

### Efor: 1 oturum

---

## Faz 16 — Property Getter/Setter

**Hedef:** Python-benzeri `@property` — hesaplanan attribute.

### Sözdizimi

```zdl
class Kutu:
    fn __init__(self, genislik, yukseklik):
        self.genislik = genislik
        self.yukseklik = yukseklik
    
    property alan:
        get:
            return self.genislik * self.yukseklik
        set(deger):
            let oran = deger / self.genislik
            self.yukseklik = oran

let k = Kutu(10, 5)
print(k.alan)          # → 50  (get)
k.alan = 100           # (set) → yukseklik = 10
print(k.yukseklik)     # → 10
```

### Alternatif Sözdizimi — Python-benzeri

```zdl
class Kutu:
    fn __init__(self, g, y):
        self.g = g
        self.y = y
    
    @property
    fn alan(self):
        return self.g * self.y
    
    @alan.setter
    fn alan(self, deger):
        self.y = deger / self.g
```

### Karar: Blok Sözdizimi veya Decorator?

**Opsiyon A — `property:` blok (yukarıdaki 1. örnek):**
- ✅ Tek yerde get+set
- ✅ Daha açık
- ❌ Yeni sözdizimi

**Opsiyon B — `@property` decorator (Python-benzeri):**
- ✅ Python alışkanlığı
- ❌ Decorator genel olarak yok
- ❌ Parse karmaşıklığı

**Öneri:** **Opsiyon A** — `property` keyword + `get`/`set` blok. Daha ZDL'ye uygun, daha az yeni kavram.

### Teknik Detaylar

**AST:**

```python
@dataclass
class PropertyDef(Node):
    name: str = ""
    getter: Optional[list] = None    # body (fn gibi)
    setter: Optional[list] = None
    setter_param: str = "deger"      # set(param) — default "deger"
```

**Parser:**

```python
def parse_stmt(self):
    # ...
    if tok.type == TokenType.PROPERTY:
        return self.parse_property()

def parse_property(self):
    tok = self.expect(TokenType.PROPERTY)
    name_tok = self.expect(TokenType.IDENT)
    self.expect(TokenType.COLON)
    self.expect(TokenType.NEWLINE)
    self.expect(TokenType.INDENT)
    
    getter = None
    setter = None
    setter_param = "deger"
    
    while not self.check(TokenType.DEDENT):
        self.consume_newlines()
        if self.check(TokenType.DEDENT):
            break
        if self.check(TokenType.IDENT) and self.peek().value == "get":
            self.advance()
            self.expect(TokenType.COLON)
            getter = self.parse_block()
        elif self.check(TokenType.IDENT) and self.peek().value == "set":
            self.advance()
            self.expect(TokenType.LPAREN)
            if self.check(TokenType.IDENT):
                setter_param = self.advance().value
            self.expect(TokenType.RPAREN)
            self.expect(TokenType.COLON)
            setter = self.parse_block()
        else:
            raise ZdlSyntaxError("expected 'get' or 'set' in property block")
    self.expect(TokenType.DEDENT)
    return ast.PropertyDef(name=name_tok.value, getter=getter,
                           setter=setter, setter_param=setter_param)
```

**Class içinde property saklama:**

```python
class Class:
    def __init__(self, ...):
        self.methods = {}
        self.attrs = {}
        self.properties = {}    # YENİ: Property objesi
        for stmt in body:
            if isinstance(stmt, ast.PropertyDef):
                self.properties[stmt.name] = Property(
                    getter=stmt.getter, setter=stmt.setter,
                    setter_param=stmt.setter_param, defining_class=self
                )
            ...

class Property:
    def __init__(self, getter, setter, setter_param, defining_class):
        self.getter = getter
        self.setter = setter
        self.setter_param = setter_param
        self.defining_class = defining_class
```

**Attribute erişimi — Property kontrolü:**

```python
# Instance.x okuma
if isinstance(target, Instance):
    if expr.name in target.cls.properties:
        prop = target.cls.properties[expr.name]
        if prop.getter is None:
            raise ZdlRuntimeError(f"property '{expr.name}' has no getter")
        return self._call_getter(prop, target, expr.line, expr.col)
    if expr.name in target.attrs:
        return target.attrs[expr.name]
    ...

# Instance.x = v atama
def _exec_attr_assign(self, stmt, env):
    target = self.eval_expr(stmt.target, env)
    value = self.eval_expr(stmt.value, env)
    if isinstance(target, Instance):
        if stmt.name in target.cls.properties:
            prop = target.cls.properties[stmt.name]
            if prop.setter is None:
                raise ZdlRuntimeError(f"property '{stmt.name}' has no setter")
            # setter body'yi çalıştır
            call_env = Environment(parent=target.cls.closure)
            call_env.define("self", target, mutable=True)
            call_env.define(prop.setter_param, value, mutable=True)
            self.exec_block(prop.setter, call_env)
            return
        target.attrs[stmt.name] = value
        return
    raise ZdlRuntimeError(...)
```

### Test Senaryoları

```zdl
class Kutu:
    fn __init__(self, g, y):
        self.g = g
        self.y = y
    property alan:
        get:
            return self.g * self.y
        set(deger):
            self.y = deger / self.g

let k = Kutu(10, 5)
print(k.alan)          # → 50
k.alan = 100           # setter çağrılır
print(k.y)             # → 10

# Sadece getter
class Sicaklik:
    fn __init__(self, c):
        self.c = c
    property f:
        get:
            return self.c * 9 / 5 + 32

let s = Sicaklik(100)
print(s.f)             # → 212.0

# Sadece setter
class Sessiz:
    property deger:
        set(v):
            print("set: {v}")

let s2 = Sessiz()
s2.deger = 42          # → set: 42

# Getter yok — hata
try:
    let x = s2.deger
catch:
    print("getter yok")

# Setter yok — hata
try:
    s.f = 100
catch:
    print("setter yok")
```

### Sınırlamalar

- **`property` sadece class body'de** — module-level yok
- **Decorator yok** — `@property` yok
- **`get`/`set` blokları** — hem olmalı, sadece biri olabilir
- **`self` implicit** — `get`/`set` body'de `self` kullanılabilir
- **Private field yok** — `_x` convention yok (v0.3 visibility)

### Efor: 1.5 oturum

---

## Faz 17 — import / Modül Sistemi

**Hedef:** `import` ile başka dosyaları çek.

### Sözdizimi

```zdl
# utils.zd
fn topla(a, b):
    return a + b

let PI = 3.14159

# main.zd
import utils
print(utils.topla(3, 4))       # → 7
print(utils.PI)                # → 3.14159

# Seçici import
from utils import topla, PI
print(topla(3, 4))
print(PI)

# Alias
import utils as u
print(u.topla(3, 4))

# from + alias
from utils import topla as add
```

### Teknik Detaylar

**AST:**

```python
@dataclass
class ImportStmt(Node):
    module_path: str = ""       # "utils" veya "path/to/utils"
    alias: Optional[str] = None
    items: Optional[list] = None  # from X import a, b

@dataclass
class FromImportStmt(Node):
    module_path: str = ""
    items: list = field(default_factory=list)  # [(name, alias), ...]
```

**Module cache:**

```python
class ModuleLoader:
    def __init__(self, search_paths=None):
        self.cache = {}  # abs_path → Module
        self.search_paths = search_paths or ["."]
    
    def load(self, name):
        # Cache'te var mı?
        if name in self.cache:
            return self.cache[name]
        # Dosyayı bul
        path = self._find_file(name)
        if path is None:
            raise ZdlRuntimeError(f"module '{name}' not found")
        # Parse + eval et
        with open(path, encoding='utf-8') as f:
            source = f.read()
        tokens = Lexer(source).tokenize()
        program = Parser(tokens).parse_program()
        # Ayrı Evaluator ile eval et
        module_eval = Evaluator()
        module_eval.run(program)
        # Modül objesi
        module = Module(name)
        module.attrs = {k: v for k, v in module_eval.global_env.values.items()}
        self.cache[name] = module
        return module
    
    def _find_file(self, name):
        for base in self.search_paths:
            candidate = os.path.join(base, name.replace('.', os.sep) + '.zd')
            if os.path.isfile(candidate):
                return candidate
            # __init__.zd paket
            candidate = os.path.join(base, name.replace('.', os.sep), '__init__.zd')
            if os.path.isfile(candidate):
                return candidate
        return None
```

**Evaluator — import:**

```python
elif isinstance(stmt, ast.ImportStmt):
    module = self.module_loader.load(stmt.module_path)
    if stmt.alias:
        env.define(stmt.alias, module, mutable=False)
    else:
        # "a.b" → a'ya kaydet (nested)
        name = stmt.module_path.split(".")[0] if "." in stmt.module_path else stmt.module_path
        env.define(name, module, mutable=False)
elif isinstance(stmt, ast.FromImportStmt):
    module = self.module_loader.load(stmt.module_path)
    for name, alias in stmt.items:
        if name not in module.attrs:
            raise ZdlRuntimeError(f"cannot import name '{name}' from '{stmt.module_path}'")
        env.define(alias or name, module.attrs[name], mutable=False)
```

**Module path çözümleme:**

- `import utils` → `./utils.zd` veya `<cwd>/utils.zd`
- `import pack.utils` → `./pack/utils.zd`
- `import pack` → `./pack/__init__.zd`

### Test Senaryoları

```zdl
# utils.zd
fn topla(a, b):
    return a + b

let PI = 3.14159

# main.zd
import utils
print(utils.topla(3, 4))        # → 7
print(utils.PI)                 # → 3.14159

# from import
from utils import topla
print(topla(3, 4))              # → 7

# Alias
import utils as u
print(u.topla(3, 4))            # → 7

# from + alias
from utils import topla as add
print(add(3, 4))                # → 7

# Hata
try:
    import yok_boyle_bir_sey
catch:
    print("modül yok")
```

### Bilinen Sınırlamalar

- **Relative import yok** — `from . import x` parse edilmez
- **Paket `__init__.zd`** — desteklenir ama test edilmedi
- **Circular import** — kısmi destek (yüklenirken döngüye girer)
- **`import *`** — desteklenmez (karmaşıklık)
- **Modül versiyonu** — yok
- **`__name__`, `__file__`** — yok

### Efor: 2.5 oturum (en zorlu faz)

**Riskler:**
- Dosya yolu çözümleme (relative, absolute, cwd)
- Circular import (A→B→A)
- Module cache stratejisi
- `sys.path` benzeri search path

---

## Faz 18 — Dosya I/O + os/sys/json

**Hedef:** Gerçek programlar için dosya sistemi entegrasyonu.

### 1. `open()` — Dosya Erişimi

```zdl
# Yazma
let f = open("test.txt", "w")
f.write("Merhaba Dünya\n")
f.close()

# Okuma
let f2 = open("test.txt", "r")
let icerik = f2.read()
print(icerik)          # → Merhaba Dünya
f2.close()

# with benzeri
let f = open("test.txt", "r")
for satir in f.readlines():
    print(satir)
f.close()
```

**Alternatif — `with`:**

`with` v0.2'de yok. Basit yaklaşım: `open()` çağrısı `File` objesi döner, `close()` elle çağrılır. (Python'un `with`'i v0.3'te.)

### 2. `os` Modülü

```zdl
print(os.getcwd())                # mevcut dizin
print(os.listdir("."))            # dosya listesi
print(os.path.exists("README.md")) # → true/false
os.mkdir("test_dir")              # dizin oluştur
os.remove("test.txt")             # dosya sil
print(os.environ["HOME"])         # env var
```

### 3. `sys` Modülü

```zdl
print(sys.argv)                   # komut satırı argümanları
print(sys.platform)               # "linux" / "darwin" / "win32"
sys.exit(0)                       # çıkış
```

### 4. `json` Modülü

```zdl
let data = {"name": "Ali", "age": 25, "scores": [90, 85, 88]}
let json_str = json.stringify(data)
print(json_str)                    # → '{"name": "Ali", ...}'
let parsed = json.parse(json_str)
print(parsed["name"])              # → Ali
```

### Teknik Detaylar

**`File` sınıfı:**

```python
class File:
    def __init__(self, fp, mode):
        self.fp = fp
        self.mode = mode
    def __repr__(self):
        return f"<File mode={self.mode}>"

FILE_METHODS = {
    "read": lambda f, args: f.fp.read(*args),
    "readline": lambda f, args: f.fp.readline(*args),
    "readlines": lambda f, args: f.fp.readlines(*args),
    "write": lambda f, args: f.fp.write(*args) or len(args[0]),
    "writelines": lambda f, args: f.fp.writelines(*args),
    "close": lambda f, args: f.fp.close(),
    "flush": lambda f, args: f.fp.flush(),
    "seek": lambda f, args: f.fp.seek(*args),
    "tell": lambda f, args: f.fp.tell(),
    "closed": lambda f, args: f.fp.closed,
}
```

**`open()` builtin:**

```python
def _builtin_open(self, args):
    if len(args) < 1:
        raise ZdlRuntimeError("open() needs at least 1 argument")
    path = args[0]
    mode = args[1] if len(args) > 1 else "r"
    try:
        fp = open(path, mode, encoding="utf-8")
    except Exception as e:
        raise ZdlRuntimeError(f"{type(e).__name__}: {e}")
    return File(fp, mode)
```

**`_lookup_method` — File tipi:**

```python
if isinstance(target, File):
    table = FILE_METHODS
```

**`os` modülü:**

```python
os_mod = Module("os")
os_mod.attrs["getcwd"] = BuiltinFunction("getcwd", lambda a: os.getcwd())
os_mod.attrs["listdir"] = BuiltinFunction("listdir", lambda a: os.listdir(*a))
os_mod.attrs["mkdir"] = BuiltinFunction("mkdir", lambda a: os.mkdir(*a) or None)
os_mod.attrs["remove"] = BuiltinFunction("remove", lambda a: os.remove(*a) or None)
os_mod.attrs["rename"] = BuiltinFunction("rename", lambda a: os.rename(*a) or None)
os_mod.attrs["environ"] = os.environ  # dict view
os_mod.attrs["path"] = Module("os.path")
os_mod.attrs["path"].attrs["exists"] = BuiltinFunction("exists", lambda a: os.path.exists(*a))
os_mod.attrs["path"].attrs["isfile"] = BuiltinFunction("isfile", lambda a: os.path.isfile(*a))
os_mod.attrs["path"].attrs["isdir"] = BuiltinFunction("isdir", lambda a: os.path.isdir(*a))
os_mod.attrs["path"].attrs["join"] = BuiltinFunction("join", lambda a: os.path.join(*a))
os_mod.attrs["path"].attrs["basename"] = BuiltinFunction("basename", lambda a: os.path.basename(*a))
os_mod.attrs["path"].attrs["dirname"] = BuiltinFunction("dirname", lambda a: os.path.dirname(*a))
self.global_env.define("os", os_mod, False)
```

**`sys` modülü:**

```python
sys_mod = Module("sys")
sys_mod.attrs["argv"] = [sys.argv[0]]  # sadece script path
sys_mod.attrs["platform"] = sys.platform
sys_mod.attrs["exit"] = BuiltinFunction("exit", lambda a: sys.exit(a[0] if a else 0))
sys_mod.attrs["version"] = sys.version
self.global_env.define("sys", sys_mod, False)
```

**`json` modülü:**

```python
json_mod = Module("json")
json_mod.attrs["stringify"] = BuiltinFunction("stringify", lambda a: json.dumps(a[0], ensure_ascii=False))
json_mod.attrs["parse"] = BuiltinFunction("parse", lambda a: json.loads(a[0]))
self.global_env.define("json", json_mod, False)
```

### Test Senaryoları

```zdl
# Dosya yazma
let f = open("test.txt", "w")
f.write("satır 1\n")
f.write("satır 2\n")
f.close()

# Dosya okuma
let f2 = open("test.txt", "r")
let icerik = f2.read()
print(icerik)         # → satır 1\nsatır 2\n
f2.close()

# Satır satır okuma
let f3 = open("test.txt")
for satir in f3.readlines():
    print("> {satir.strip()}")
f3.close()

# os
print(os.getcwd())
print(os.path.exists("test.txt"))   # → true
let files = os.listdir(".")
print("test.txt" in files)           # → true

# json
let obj = {"name": "Ali", "age": 25, "scores": [90, 85]}
let s = json.stringify(obj)
print(s)                              # → {"name": "Ali", ...}
let obj2 = json.parse(s)
print(obj2["name"])                   # → Ali

# Dosyaya JSON yaz/oku
let f = open("data.json", "w")
f.write(json.stringify(obj))
f.close()

let f2 = open("data.json", "r")
let loaded = json.parse(f2.read())
f2.close()
print(loaded["name"])                 # → Ali

# sys
print(sys.platform)                   # → linux
print(sys.argv)                       # → ["main.py", ...]
```

### Sınırlamalar

- **`with` statement yok** — manuel `close()`
- **Binary mode** — `open(..., "rb")` çalışır ama `bytes` tipi yok → string olarak döner
- **`os.environ`** — dict-like view (mutasyon sınırlı)
- **`json.parse` hataları** — `ZdlRuntimeError` fırlatır
- **`json.stringify` `none`** → `null` (Python gibi)

### Efor: 1.5 oturum

---

## Faz 19 — Hata Mesajları 2.0 + assert

**Hedef:** Hata mesajlarını **öğretici** hale getir — kaynak satır göster, öneri sun.

### 1. Kaynak Satır Gösterimi

```
$ zdl main.zd
main.zd:5: RuntimeError: 'x' is not defined
  5 | print(x)
    |       ^
```

Kaynak satır + alt çizgi + kolon işareti.

### 2. Yakın İsim Önerisi

```
main.zd:5: RuntimeError: 'prit' is not defined
  5 | prit("hello")
    | ^^^^
  Did you mean 'print'?
```

**Levenshtein distance** ile en yakın sembolü bul.

### 3. Tip Hatalarında Açıklama

```
main.zd:5: RuntimeError: TypeError: unsupported operand type(s)
  5 | let x = "hello" + 5
    |         ^^^^^^^
  Cannot add str and int. Use str(5) to convert.
```

### Teknik Detaylar

**Error sınıfları — kaynak bilgisi:**

```python
class ZdlError(Exception):
    def __init__(self, msg, line=None, col=None, source_line=None, hint=None):
        self.msg = msg
        self.line = line
        self.col = col
        self.source_line = source_line
        self.hint = hint
        super().__init__(self._format())
    
    def _format(self):
        parts = [f"{self.__class__.__name__}: {self.msg}"]
        if self.line and self.source_line:
            parts.append(f"  {self.line} | {self.source_line}")
            if self.col:
                parts.append(f"    | {' ' * (self.col - 1)}^")
        if self.hint:
            parts.append(f"  Hint: {self.hint}")
        return "\n".join(parts)
```

**main.py — kaynak bilgisini error'a ekle:**

```python
def run_source(source, filename="<input>"):
    try:
        tokens = Lexer(source).tokenize()
        program = Parser(tokens).parse_program()
        Evaluator(source=source).run(program)
    except ZdlError as e:
        print(f"{filename}: {e}", file=sys.stderr)
        sys.exit(1)
```

**`Evaluator` — source line erişimi:**

```python
class Evaluator:
    def __init__(self, source=None):
        self.source_lines = source.split("\n") if source else []
        ...
    
    def _attach_source(self, error, line):
        if error.source_line is None and line and 0 < line <= len(self.source_lines):
            error.source_line = self.source_lines[line - 1]
        return error
```

**`ZdlRuntimeError` yakalamada otomatik ekle:**

```python
def _runtime_error(self, msg, line=None, col=None, hint=None):
    err = ZdlRuntimeError(msg, line, col, hint=hint)
    return self._attach_source(err, line)
```

**Levenshtein — suggestion:**

```python
def _suggest(self, name, candidates):
    """En yakın isim önerisi"""
    def levenshtein(a, b):
        if len(a) < len(b):
            return levenshtein(b, a)
        if not b:
            return len(a)
        prev = list(range(len(b) + 1))
        for i, ca in enumerate(a):
            curr = [i + 1]
            for j, cb in enumerate(b):
                curr.append(min(
                    prev[j + 1] + 1,     # silme
                    curr[j] + 1,          # ekleme
                    prev[j] + (ca != cb)  # değişim
                ))
            prev = curr
        return prev[-1]
    
    best = min(candidates, key=lambda c: levenshtein(name, c))
    if levenshtein(name, best) <= 2:
        return best
    return None
```

`Environment.get` içinde:

```python
def get(self, name, line=None, col=None, evaluator=None):
    if name in self.values:
        return self.values[name][0]
    if self.parent:
        return self.parent.get(name, line, col, evaluator)
    # Bulunamadı — öneri
    hint = None
    if evaluator:
        all_names = list(self.values.keys())
        # Tüm scope'ları topla
        all_names = evaluator._all_visible_names(self)
        suggestion = evaluator._suggest(name, all_names)
        if suggestion:
            hint = f"did you mean '{suggestion}'?"
    raise ZdlRuntimeError(f"'{name}' is not defined", line, col, hint=hint)
```

### 4. `assert` — Faz 11'de eklendi (bu fazda hata mesajı iyileştir)

```zdl
assert x > 0, "x pozitif olmalı"
```

Başarısız olursa:

```
main.zd:5: AssertionError: x pozitif olmalı
  5 | assert x > 0, "x pozitif olmalı"
    | ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
```

### Test Senaryoları

```zdl
# Undefined var
print(prit("hi"))
# → RuntimeError: 'prit' is not defined
# →   Hint: did you mean 'print'?

# Tip hatası
let x = "hello" + 5
# → RuntimeError: TypeError: ...
# →   Hint: cannot add str and int, use str(5)

# Attribute hatası
let d = {"a": 1}
print(d.foo)
# → RuntimeError: ...
# →   Hint: did you mean 'get'?

# assert
assert 5 > 10, "5 büyük olmalı"
# → AssertionError: 5 büyük olmalı
# →   kaynak satır gösterilir
```

### Efor: 1 oturum

---

## Faz 20 — Release + Dokümantasyon

**Hedef:** v0.2.0'ı paketle.

### Görevler

- ⬜ `__version__ = "0.2.0"`
- ⬜ `pyproject.toml` — version bump
- ⬜ README güncelle:
  - Yeni özellikler (import, inheritance, assert, json, os, sys)
  - Roadmap: v0.2.0 ✅, v0.3.0 planla
  - SSS'ye yeni sorular (import nasıl, kalıtım nasıl)
  - Örnek programlar genişlet
- ⬜ `CHANGELOG.md` oluştur
- ⬜ `examples/` yeni örnekler:
  - `phase11_assert.zd`
  - `phase12_slice_assign.zd`
  - `phase13_dict_comp.zd`
  - `phase14_inheritance.zd`
  - `phase15_class_methods.zd`
  - `phase16_property.zd`
  - `phase17_import.zd` + `utils.zd`
  - `phase18_file_io.zd`
  - `phase19_errors.zd`
  - `real_apps/todo.zd` — dosya + json ile tam uygulama
- ⬜ `git tag -a v0.2.0`
- ⬜ GitHub release notu

### CHANGELOG Taslağı

```markdown
# Changelog

## v0.2.0 — 2026-12-24

### Added

- `assert` statement
- Slice assignment (`lst[1:3] = [9, 9]`)
- Multiple assignment (`a, b = 1, 2`, `a, b = b, a`)
- Dict comprehension (`{k: v for ...}`)
- Nested list comprehension (`[x for a in ... for x in a]`)
- Inheritance (`class B(A):`)
- `super()` calls
- Class-level `let`/`var`
- `static fn` and `class fn` methods
- `property` getter/setter
- `import` statement (`import foo`, `from foo import bar`)
- `open()` and `File` class
- `os` module
- `sys` module
- `json` module
- Error messages with source line + hints
- Levenshtein-based "did you mean" suggestions

### Changed

- Class body now allows `let`, `var`, `fn`, `static fn`, `class fn`, `property`
- Error format: includes source line and column caret

### Fixed

- `not` operator precedence (now matches Python)

### Breaking Changes

- `class` keyword now requires `class B(A):` syntax for inheritance (existing classes still work)
- `assert` is now a reserved keyword

## v0.1.0 — 2026-12-24

İlk sürüm. Bkz. v0.1.0 release notes.
```

### Efor: 0.5 oturum

---

## Teknik Riskler

### Yüksek Risk

| Risk | Etki | Azaltma |
|------|------|---------|
| `super()` semantic karmaşıklığı | OOP tamamlanmaz | Basit MRO, tek kalıtım, Python'dan farklı kabul et |
| Circular import | Modül sistemi çalışmaz | Kısmi destek, dokümante et |
| `import` path çözümleme | Platform farkları | Sadece cwd + relative, `PYTHONPATH` benzeri yok |
| Multiple inheritance | C3 linearization karmaşık | v0.2'de **yasak**, v0.3'e ertele |

### Orta Risk

| Risk | Etki | Azaltma |
|------|------|---------|
| Property setter semantic | Attribute assign karmaşıklaşır | Sadece class body'de, `get`/`set` blok |
| Class-level + instance-level çakışma | Hata mesajı zor | `Class.attrs` vs `Instance.attrs` net ayrım |
| `assert` keyword çakışması | Eski kod bozulur | v0.2'den önce `assert` kullanılmadı |
| Dict comprehension parse | `{k: v}` vs `{k: v for ...}` | Lookahead ile çözülür |

### Düşük Risk

| Risk | Etki | Azaltma |
|------|------|---------|
| Slice assign step≠1 | Sınırlı destek | "not supported" hatası net |
| Multiple assign `var`/`let` karışık | Syntax karmaşık | Sadece aynı tür, karma yasak |
| `os.environ` mutasyonu | Dict değil view | Read-only kabul et |

---

## Test Stratejisi

### 1. Örnek Dosyalar (Zorunlu)

Her faz için en az 1 örnek dosya `examples/`:

- `phase11_assert.zd`
- `phase12_slice_assign.zd`
- `phase12_multi_assign.zd`
- `phase13_dict_comp.zd`
- `phase13_nested_comp.zd`
- `phase14_inheritance.zd`
- `phase14_super.zd`
- `phase15_class_methods.zd`
- `phase15_class_attrs.zd`
- `phase16_property.zd`
- `phase17_import.zd` + `utils.zd`
- `phase18_file_io.zd`
- `phase18_json.zd`
- `phase19_errors.zd`
- `phase19_assert.zd`

### 2. Regresyon Testi

Her yeni fazdan sonra **tüm eski örnekler** çalışmalı:

```bash
for f in examples/*.zd; do
    echo "=== $f ==="
    python main.py "$f" || echo "FAILED: $f"
done
```

### 3. Hata Yolu Testleri

Her özelliğin **hata yolu** test edilmeli:

```zdl
# Slice assign — string immutable
try:
    "abc"[0:2] = "x"
catch:
    print("string slice assign yasak")
```

### 4. REPL Testi

Yeni özellikler REPL'de de çalışmalı:

```bash
echo -e "let a, b = 1, 2\na + b\n.quit" | zdl
```

### 5. `import` Testleri

Ayrı klasörde:

```
examples/imports/
├── main.zd
├── utils.zd
└── pack/
    ├── __init__.zd
    └── inner.zd
```

`main.zd` → `import utils` + `import pack` + `from pack.inner import ...`

### 6. Error Message Testleri

Her hata mesajı için **snapshot test**:

```python
def test_error_suggestions():
    # 'prit' → 'print' önerisi
    source = 'prit("hi")'
    result = run(source)
    assert "did you mean 'print'" in result.stderr
```

**Not:** v0.2.0'da resmi test framework **yok**. `examples/` + elle doğrulama. v0.3.0'da pytest entegrasyonu planlanır.

---

## Breaking Changes

### 1. `assert` — Yeni Reserved Keyword

Eski kod `assert = 5` gibi bir değişken tanımladıysa **bozulur**. (Muhtemel değil — v0.1.0'da `assert` keyword değildi ama kullanılmadı.)

**Migration:**
```zdl
# Eski
let assert = 5

# Yeni
let assertion = 5
```

### 2. `static` — Yeni Reserved Keyword

`static` değişken adı yasak.

### 3. `property` — Yeni Reserved Keyword

`property` değişken adı yasak.

### 4. `import`, `from`, `as` — Yeni Reserved Keyword

`import = 5` gibi kullanımlar bozulur.

### 5. `class B(A):` — Geriye Uyumlu

`class B:` (base'siz) **hâlâ çalışır**. `class B(A):` yeni.

### 6. Error Message Format Değişikliği

Eski test'lerde `str(err)` formatı değişebilir — `ZdlError` mesajı artık kaynak satır içerir. **Program davranışı aynı**, sadece stderr formatı farklı.

---

## v0.1.0'dan Geçiş

### Uyumluluk Garantisi

- ✅ Tüm v0.1.0 **sözdizimi** çalışır
- ✅ Tüm v0.1.0 **builtin**'ler çalışır
- ✅ Tüm v0.1.0 **modüller** (`math`, `random`, `time`) çalışır
- ✅ Tüm v0.1.0 **REPL** davranışı çalışır
- ✅ Tüm v0.1.0 **CLI** seçenekleri çalışır

### Kırılan (Bilinçli)

- ❌ `assert` değişken adı artık yasak
- ❌ `static` değişken adı artık yasak
- ❌ `property` değişken adı artık yasak
- ❌ `import` değişken adı artık yasak

### Migration Rehberi

**1. Yeni keyword çakışması:**

```zdl
# v0.1.0
let static = "merhaba"

# v0.2.0
let sabit = "merhaba"
```

**2. Error message parse eden kod varsa:**

`str(error)` formatı değişti. Program davranışı aynı.

**3. New features — opsiyonel:**

Hiçbir yeni özelliği kullanmak **zorunda değilsin**. v0.2.0 ile yazdığın v0.1.0 kodu **çalışmaya devam eder**.

---

## Release Checklist

v0.2.0 tag atmadan önce:

### Kod

- [ ] Tüm fazlar tamamlandı
- [ ] `__version__ = "0.2.0"` güncellendi
- [ ] `pyproject.toml` version bump
- [ ] Tüm `examples/*.zd` çalışıyor
- [ ] REPL test edildi
- [ ] CLI `--version`, `--help` doğru

### Test

- [ ] `phase11` – `phase19` örnekleri yazıldı
- [ ] `real_apps/todo.zd` çalışıyor
- [ ] Regresyon: tüm v0.1.0 örnekleri çalışıyor
- [ ] Hata yolu testleri (her özellik için)
- [ ] `import` testleri (ayrı klasör)
- [ ] Error message snapshot'ları

### Dokümantasyon

- [ ] `README.md` v0.2.0 özellikleri ile güncellendi
- [ ] `CHANGELOG.md` yazıldı
- [ ] `PLAN.md` → `COMPLETED.md` veya güncellendi
- [ ] `examples/` — yeni örnekler
- [ ] `SSS` güncellendi (`import`, kalıtım, `json`)

### Sürüm

- [ ] `git tag -a v0.2.0 -m "..."`
- [ ] GitHub release notu yazıldı
- [ ] README rozetleri güncellendi
- [ ] Roadmap güncellendi (v0.2.0 → ✅)
- [ ] v0.3.0 planlama başladı

### Yayın

- [ ] `pip install -e .` test edildi
- [ ] `pip install zdl` (PyPI'ya yayın — opsiyonel)
- [ ] ZeroDay Club'a duyuruldu

---

## Efor Özeti

| Faz | Açıklama | Efor |
|-----|----------|------|
| 11 | `assert` + küçük | 0.5 |
| 12 | Slice assign + multi-assign | 1 |
| 13 | Dict + nested comprehension | 1.5 |
| 14 | Kalıtım + `super()` | 1.5 |
| 15 | Class-level + static/class method | 1 |
| 16 | Property | 1.5 |
| 17 | `import` | 2.5 |
| 18 | Dosya I/O + stdlib | 1.5 |
| 19 | Hata mesajları | 1 |
| 20 | Release | 0.5 |
| **Toplam** | | **~12.5 oturum** |

**Tahmini takvim:** Haftada 2 oturum → ~6-7 hafta
**Motivasyon:** v0.2.0 sonrası ZDL **gerçek program** yazmak için hazır

---

## Notlar

### v0.3.0'a Ertelenenler

- Multiple inheritance (C3 linearization)
- `async`/`await`
- Generators (`yield`)
- Decorators (`@foo`)
- Type hints
- `with` statement
- `os.environ` full dict mutasyonu
- `import *`

### Belirsiz / Fikir

- `isinstance` / `issubclass`
- `__repr__` (sadece `__str__` var)
- `__eq__`, `__lt__` (operator overloading)
- `enum` (builtin enum)
- `try/else/finally` (`else` var mı?)
- `for/else`, `while/else` (Python pattern)
- `del` class-level
- `class` inheritance with class-level

### Pedagojik Notlar (ZeroDay Club)

- **Faz 14 (kalıtım)** — OOP dersinde "kalıtım nedir" anlattıktan sonra
- **Faz 17 (import)** — "modüler programlama" dersinde
- **Faz 18 (dosya I/O)** — "gerçek program" dersinde
- **Faz 19 (hata)** — "debugging" dersinde

Her faz **bir ders oturumuna** karşılık gelecek şekilde tasarlandı.

---

<div align="center">

**ZDL v0.2.0 Plan** — "Dili gerçek programlar için tamamla"

_"Python kadar okunaklı, biraz daha dürüst, biraz daha güçlü."_

</div>
