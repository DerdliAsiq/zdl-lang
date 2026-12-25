<div align="center">

<img src="logo.jpg" alt="ZDL Logo" width="200"/>

# ZDL — ZeroDay Language

**Python kadar okunaklı, biraz daha dürüst, biraz daha güçlü.**

ZeroDay Club için eğitim amaçlı geliştirilmiş, Python'dan esinlenmiş programlama dili.

[![Version](https://img.shields.io/badge/version-0.6.0-blue.svg)]()
[![Python](https://img.shields.io/badge/python-3.10%2B-yellow.svg)]()
[![License](https://img.shields.io/badge/license-MIT-green.svg)]()
[![Dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen.svg)]()

</div>

---

## İçindekiler

- [Neden ZDL?](#neden-zdl)
- [Kurulum](#kurulum)
- [Hızlı Başlangıç](#hızlı-başlangıç)
- [v0.4.0 — Yeni Özellikler](#v040--yeni-özellikler)
- [v0.3.0 — Yeni Özellikler](#v030--yeni-özellikler)
- [v0.2.0 — Yeni Özellikler](#v020--yeni-özellikler)
- [Dil Rehberi](#dil-rehberi)
- [Standart Kütüphane](#standart-kütüphane)
- [REPL](#repl)
- [Örnek Programlar](#örnek-programlar)
- [Mimari](#mimari)
- [Python'dan Farklar](#pythondan-farklar)
- [SSS](#sss)
- [Roadmap](#roadmap)
- [Katkı](#katkı)
- [Lisans](#lisans)

---

## Neden ZDL?

ZDL, "öğrenmek için tasarlanmış" bir dildir. Python'un okunaklılığını
koruyup üstüne **açıklık** ve **güç** ekler. Python'un yerine geçmeyi
hedeflemez: Python bytecode'una derlenen, kontrollü ve hataları erken
gösteren bir **eğitim / ilk dil** katmanıdır.

### Üç Temel İlke

**1. Açıklık (Explicitness)**

Python'da bir değişkenin değişip değişmeyeceği kodda görünmez:

```python
# Python — bu değişken değişebilir mi? Belli değil.
x = 5
x = 10
```

ZDL'de bu **kodda yazılı**:

```zdl
let x = 5          # immutable — değiştirilemez
var y = 10         # mutable — değiştirilebilir
y = 20             # OK
# x = 6            # ERROR: 'x' is immutable
```

**2. Dikgenlik (Orthogonality)**

Az sayıda kavram, çok sayıda kombinasyon:

```zdl
let result = [1, 2, 3, 4, 5]
    |> filter(fn(n): n % 2 == 0)
    |> map(fn(n): n * n)
# → [4, 16]
```

**3. Kademeli Karmaşıklık**

Basit şeyler basit, karmaşık şeyler mümkün. `match/case` kullanmak
zorunda değilsin — ama istersen gücü orada.

### Python'dan Farkımız

| Özellik | Python | ZDL |
|---------|--------|-----|
| Değişken | `x = 5` (örtük mutable) | `let x = 5` / `var x = 5` |
| Fonksiyon | `def` | `fn` |
| String interpolation | `f"Hello {name}"` | `"Hello {name}"` |
| Pipe | yok | `\|>` |
| Range | `range(5)` | `0..5` |
| Hata | `raise` / `except` | `throw` / `catch` |
| Boolean | `True` / `False` | `true` / `false` |
| `None` | `None` | `none` |
| Pattern matching | `match/case` (3.10+) | `match/case` (0.1.0'dan) |
| Modül | `import math` | `math.sqrt(16)` (builtin) + `import utils` (.zd) |
| Derleme kontrolü | çalışma zamanında | `zdl check`: kapsam, tanımsız isim, `let` değişmezliği |
| Hata yakalama | geniş `except Exception` | yalnızca veri hataları `catch` edilir; programlama hataları gizlenmez |

---

## Kurulum

### Geliştirme Modu (önerilen)

```bash
git clone <repo> zdl-lang
cd zdl-lang
pip install -e .
```

Sonra her yerden:

```bash
zdl                       # REPL başlat
zdl examples/phase6.zd    # dosya çalıştır
zdl --version             # sürüm göster
zdl --help                # yardım
```

### pip olmadan

```bash
python main.py              # REPL
python main.py program.zd   # dosya çalıştır
python -m zdl               # aynı etki
```

### Python olmadan (tek dosyalık paket)

**Windows:** [Son sürümden](https://github.com/DerdliAsiq/zdl-lang/releases/latest)
`zdl-setup-windows-x64.exe` dosyasını indirip kurun, yeni bir CMD açıp `zdl` yazın.

**Linux / macOS:** aynı sayfadan `zdl-fast-*.tar.gz` (PyPy'li, hızlı) veya
`zdl-linux-x64` / `zdl-macos-arm64` (CPython tek dosya) indirip
[INSTALL.md](INSTALL.md) içindeki adımları izleyin. Python gerekmez;
`import gui` pencere köprüsü yalnızca CPython tek dosya paketinde çalışır. Kaynaktan derleme ve paket
içi modül yolları için bkz. [INSTALL.md](INSTALL.md).

### Gereksinimler

- Kaynak koddan: **Python 3.10+** (standart kütüphane yeterli)
- **Hiçbir dış bağımlılık yok** — sadece Python stdlib
- Paket derlemek için isteğe bağlı: `pip install -e ".[build]"` (PyInstaller)
- Platform: Linux, macOS, Windows (test edilen: CachyOS Linux)
- Dil kuralları: [SPEC.md](SPEC.md)

---

## Hızlı Başlangıç

`merhaba.zd` dosyası oluştur:

```zdl
let isim = "ZeroDay"
print("Merhaba, {isim}!")

fn faktoriyel(n):
    if n <= 1:
        return 1
    return n * faktoriyel(n - 1)

print("5! = {faktoriyel(5)}")
```

Çalıştır:

```bash
zdl merhaba.zd
```

Çıktı:

```
Merhaba, ZeroDay!
5! = 120
```

---

## v0.4.0 — Yeni Özellikler

> Çalışır örnekler: `examples/tahmin.zd`, `examples/phase23.zd`, `examples/phase24.zd`.

### Kullanıcıdan Bilgi Alma ve Hata Yakalama

`catch` artık `int("x")`, `1 / 0`, olmayan dosya gibi **veri hatalarını** da yakalar:

```zdl
fn yas_sor():
    while true:
        try:
            return int(input("Yaşın: "))
        catch ValueError:
            print("Lütfen bir sayı yaz")
```

### Kendi Hata Sınıfın ve Birden Çok `catch`

```zdl
class YetersizBakiye(ValueError):
    fn __init__(self, eksik):
        super().__init__("{eksik} TL eksik")
        self.eksik = eksik

try:
    throw YetersizBakiye(50)
catch KeyError:
    print("anahtar yok")
catch YetersizBakiye as e:
    print(e.message, e.eksik)    # 50 TL eksik 50
```

### Varsayılan ve İsimli Argümanlar, `**kwargs`

```zdl
fn selam(ad, mesaj="Merhaba"):
    return "{mesaj} {ad}"

print(selam("Ali"), selam(mesaj="Hey", ad="Can"))
print(sorted(["armut", "nar"], key=len, reverse=true))

fn izle(f):
    return fn(*args, **kwargs): f(*args, **kwargs)
```

Varsayılan değer her çağrıda yeniden hesaplanır; `fn f(l=[])` güvenlidir.

### Sınıflarda İşleçler

```zdl
class Vektor:
    fn __init__(self, x=0, y=0):
        self.x = x
        self.y = y
    fn __add__(self, o): return Vektor(self.x + o.x, self.y + o.y)
    fn __eq__(self, o): return self.x == o.x and self.y == o.y
    fn __str__(self): return "({self.x}, {self.y})"

print(Vektor(1, 2) + Vektor(y=1))    # (1, 3)
```

Diğerleri: `__sub__`, `__mul__`, `__truediv__` ve öteki işleçler, `__lt__`, `__len__`, `__iter__`
(liste döndürebilir), `__getitem__`, `__setitem__`, `__contains__`, `__call__`, `__bool__`, `__hash__`.

### Yazım Kolaylıkları

```zdl
let fiyat = 1234.5
print("{fiyat:.2f} {fiyat:,.0f} [{'sol':<6}]")    # biçim: Python'daki gibi
let metin = """Birden çok
satır"""
print(0xFF, 1_000_000, 1.5e3, 6 & 3)
if fiyat is not none: print("tek satırda")

match -1:
    case -1: print("eksi bir")
    case int(): print("başka tam sayı")
    case _: pass
```

Ayrıca: `type(x)`, `isinstance(x, int)`, `list`, `tuple`, `dict`, `set`, `ord`, `chr`, `abs`, `round`,
`min`, `max`; `liste.extend`, `metin.title`, `sozluk.setdefault`; `for satir in dosya:`.

---

## v0.3.0 — Yeni Özellikler

> `examples/phase21.zd` bu bölümdeki dil özelliklerini çalışır halde gösterir.

### `with`

Blok nasıl biterse bitsin (hata, `return`, `break`) `__exit__` çağrılır; dosya kapanır:

```zdl
with open("notlar.txt", "w") as f:
    f.write("merhaba")

class Kaynak:
    fn __enter__(self):
        return self
    fn __exit__(self, tip, mesaj):   # hata yoksa ikisi de none
        print("kapandı")
```

### `*args`

```zdl
fn topla(ilk, *kalan):       # kalan: liste
    return ilk + sum(kalan)

let sayilar = [1, 2, 3]
print(topla(*sayilar))       # 6
```

### Dekoratörler

`fn`, `class` ve metotlarda çalışır; alttaki dekoratör önce uygulanır:

```zdl
fn izle(f):
    fn sarmal(*args):
        print("çağrı {args}")
        return f(*args)
    return sarmal

@izle
fn ekle(a, b):
    return a + b
```

### Çoklu Kalıtım

Arama sırası Python'daki gibidir (C3). `class D(B, C):` için D, B, C, sonra ortak taban:

```zdl
class A:
    fn ad(self):
        return "A"
class B(A):
    fn ad(self):
        return "B>" + super().ad()
class C(A):
    fn ad(self):
        return "C>" + super().ad()
class D(B, C):
    let x = 1

print(D().ad())              # B>C>A
```

### Araçlar

- `zdl check` artık kapsamları tanır: bloğun dışında kullanılan yerel ismi bulur
- `zdl lsp` ve [VS Code uzantısı](INSTALL.md): yazarken hata, tamamlama, tanıma gitme

---

## v0.2.0 — Yeni Özellikler

> `examples/phase11.zd` – `examples/phase20.zd` bu bölümdeki tüm özellikleri
> çalışır halde gösterir.

### `assert`

Başarısız olan `assert`, yakalanabilir bir `AssertionError` fırlatır:

```zdl
let x = 5
assert x > 0, "x pozitif olmalı"
try:
    assert false, "bu başarısız"
catch AssertionError as e:
    print("assert: {e}")
```

### Multiple Assignment ve Slice Assignment

```zdl
let a, b = 1, 2
var p, q = 10, 20
p, q = q, p              # swap
let (first, second) = (10, 20)
let [f, s] = [30, 40]
let (x, (y, z)) = (1, (2, 3))

var lst = [1, 2, 3, 4, 5]
lst[1:4] = [20, 30, 40]  # → [1, 20, 30, 40, 5]
lst[::2] = [9, 9, 9]     # → [9, 20, 9, 40, 9]
```

### Dict ve Nested Comprehension

```zdl
let kareler = {x: x * x for x in 0..5 if x % 2 == 0}
let ciftler = [(x, y) for x in 0..3 for y in 0..3 if x != y]
let matris = [[x * y for y in 0..3] for x in 0..3]
```

### Kalıtım ve `super()`

Çoklu kalıtım için bkz. [v0.3.0](#v030--yeni-özellikler).

```zdl
class Hayvan:
    fn __init__(self, ad):
        self.ad = ad
    fn ses(self):
        return "..."

class Kedi(Hayvan):
    fn __init__(self, ad, renk):
        super().__init__(ad)
        self.renk = renk
    fn ses(self):
        return "miyav"

let k = Kedi("Pamuk", "beyaz")
print(k.ses())
```

### Class-level Alanlar, `static fn`, `class fn`, `pub`

```zdl
class Daire:
    let pi = 3.14159
    pub fn __init__(self, r):
        self.r = r
    fn alan(self):
        return Daire.pi * self.r * self.r
    static fn cevre(r):
        return 2 * Daire.pi * r

class Kisi:
    fn __init__(self, ad):
        self.ad = ad
    class fn from_upper(name):
        return Kisi(name.upper())

print(Daire.cevre(2))
print(Kisi.from_upper("ali").ad)
```

### Property Getter / Setter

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
print(k.alan)       # → 50
k.alan = 100        # → y = 10
```

### `import` / Modül Sistemi

```zdl
# utils.zd
fn topla(a, b):
    return a + b
let PI = 3.14
```

```zdl
# main.zd
import utils as u
from utils import topla as add, PI
print(u.topla(3, 4), add(5, 6), PI)
```

`import pack.utils` → `pack/utils.zd` (`pack.utils.ad` ile erişilir);
`import pack` → `pack/__init__.zd`.
Modüller önbelleğe alınır ve döngüsel import engellenir.

### Dosya I/O, `os`, `sys`, `json`

```zdl
let yol = os.path.join(os.getcwd(), "demo.txt")
let f = open(yol, "w")
f.write("Merhaba ZDL\n")
f.close()
print(os.path.exists(yol))
os.remove(yol)
print(json.stringify({"a": [1, true, none]}))
print(json.parse('{{"x": 42}}')["x"])
```

### Hata Mesajları 2.0

Hatalar artık kaynak satırını, işaretçiyi ve mümkünse öneriyi gösterir:

```
main.zd:1: RuntimeError: 'prit' is not defined (line 1, col 7)
  1 | prit("hello")
    |       ^
  Hint: did you mean 'print'?
```

---

## Dil Rehberi

Bu bölüm ZDL'nin **tüm** sözdizimini örneklerle anlatır.

### Değişkenler

Her değişken **açıkça** immutable (`let`) veya mutable (`var`) olarak tanımlanır.

#### `let` — Immutable Binding

```zdl
let pi = 3.14
let isim = "Ali"
let sayilar = [1, 2, 3]

# pi = 3.15       # RuntimeError: 'pi' is immutable
```

Bir `let` bağlaması **asla** yeniden atanamaz. Bu, niyeti kodda görünür kılar.

#### `var` — Mutable Binding

```zdl
var sayac = 0
sayac = 1          # OK
sayac += 1         # OK
sayac = sayac * 2  # OK
print(sayac)       # → 4
```

#### Yeniden Tanımlama Yasak

```zdl
let x = 5
let x = 10         # RuntimeError: 'x' is already defined
```

#### İç İçe Kapsam

```zdl
let x = 5
if true:
    let x = 10     # bu farklı bir x (blok scope)
    print(x)       # → 10
print(x)           # → 5
```

Her blok kendi `Environment`'ına sahiptir.

---

### Veri Tipleri

ZDL'nin **8 temel tipi** vardır:

| Tip | Örnek | Açıklama |
|-----|-------|----------|
| `int` | `42`, `-7`, `0` | Tamsayı (sınırsız hassasiyet) |
| `float` | `3.14`, `1e-5`, `2.0` | Kayan nokta (IEEE 754) |
| `str` | `"merhaba"`, `'selam'` | Karakter dizisi |
| `bool` | `true`, `false` | Mantıksal |
| `none` | `none` | Boş değer |
| `list` | `[1, 2, 3]` | Sıralı, mutable dizi |
| `dict` | `{"a": 1, "b": 2}` | Anahtar-değer haritası |
| `tuple` | `(1, 2, 3)` | Sıralı, immutable demet |

#### Tip Dönüşümleri

```zdl
print(int("42"))       # → 42
print(float("3.14"))   # → 3.14
print(str(42))         # → '42'
print(bool(0))         # → false
print(bool(1))         # → true
```

---

### Operatörler

#### Aritmetik

| Operatör | Anlam | Örnek | Sonuç |
|----------|-------|-------|-------|
| `+` | Toplama / birleştirme | `3 + 4` | `7` |
| `-` | Çıkarma | `10 - 3` | `7` |
| `*` | Çarpma / tekrar | `3 * 4` | `12` |
| `/` | Bölme (float) | `10 / 3` | `3.333...` |
| `//` | Tam bölme | `10 // 3` | `3` |
| `%` | Mod | `10 % 3` | `1` |
| `**` | Üs | `2 ** 10` | `1024` |

#### Karşılaştırma

```zdl
print(5 == 5)      # → true
print(5 != 3)      # → true
print(5 < 10)      # → true
print(5 >= 5)      # → true
```

#### Mantıksal (Kısa Devre)

```zdl
print(true and false)     # → false
print(true or false)      # → true
print(not true)           # → false

fn side_effect():
    print("çalıştı")
    return true

print(false and side_effect())    # → false (side_effect ÇALIŞMAZ)
print(true or side_effect())      # → true  (side_effect ÇALIŞMAZ)
```

#### Membership

```zdl
print(3 in [1, 2, 3])             # → true
print(5 in [1, 2, 3])             # → false
print(5 not in [1, 2, 3])         # → true
print("ell" in "hello")           # → true
print("a" in {"a": 1, "b": 2})    # → true
print(5 in 0..10)                 # → true
print(15 in 0..10)                # → false
```

#### Zincirli Karşılaştırma

```zdl
let x = 5
print(0 < x < 10)        # → true
print(1 <= x <= 5)       # → true
print(1 < 2 < 3 < 4 < 5) # → true
```

Zincirli karşılaştırma **kısa devre** yapar.

#### Ternary

```zdl
let yas = 18
let etiket = "yetişkin" if yas >= 18 else "çocuk"
print(etiket)   # → yetişkin
```

#### Augmented Assignment

```zdl
var x = 10
x += 5      # x = x + 5  → 15
x -= 3      # → 12
x *= 2      # → 24
x /= 4      # → 6.0
x //= 2     # → 3.0
x %= 2      # → 1.0
x **= 10    # → 1.0

var lst = [1, 2, 3]
lst[0] += 10    # → [11, 2, 3]

var d = {"a": 1}
d["a"] += 100   # → {"a": 101}
```

#### Range Operatörleri

```zdl
0..5      # → 0, 1, 2, 3, 4  (exclusive)
0..=5     # → 0, 1, 2, 3, 4, 5  (inclusive)

for i in 0..5:
    print(i)

print(len(0..10))     # → 10
print(5 in 0..10)     # → true
```

---

### String Interpolation

ZDL'nin string interpolasyonu **prefix'siz** çalışır — `f"..."` yazmana gerek yok.

```zdl
let isim = "World"
print("Hello, {isim}!")         # → Hello, World!
print("1 + 1 = {1 + 1}")        # → 1 + 1 = 2
print("2 ** 10 = {2 ** 10}")    # → 2 ** 10 = 1024

fn kare(n):
    return n * n

print("kare(5) = {kare(5)}")    # → kare(5) = 25

# Literal { karakteri
print("Literal: {{isim}}")      # → Literal: {isim}
```

String içinde **tırnak kaçışı** çalışır:

```zdl
let d = {"a": 1}
print("a = {d[\"a\"]}")         # → a = 1
```

**Kaçış dizileri:**

| Dizi | Anlam |
|------|-------|
| `\n` | Yeni satır |
| `\t` | Tab |
| `\\` | Ters eğik çizgi |
| `\"` | Çift tırnak |
| `\'` | Tek tırnak |

---

### Kontrol Akışı

#### `if / elif / else`

```zdl
let x = 42

if x < 10:
    print("küçük")
elif x < 100:
    print("orta")
else:
    print("büyük")
```

Her dal kendi `Environment`'ına sahiptir.

#### `while`

```zdl
var i = 0
while i < 5:
    print(i)
    i += 1

# break / continue
var i = 0
while true:
    if i >= 3:
        break
    i += 1
print(i)   # → 3
```

#### `for` — Range

```zdl
for i in 0..5:
    print(i)     # → 0, 1, 2, 3, 4

for i in 0..=5:
    print(i)     # → 0, 1, 2, 3, 4, 5
```

#### `for` — Koleksiyonlar

```zdl
for x in [10, 20, 30]:
    print(x)

for c in "merhaba":
    print(c)

for k in {"a": 1, "b": 2}:
    print(k)      # → "a", "b" (anahtarlar)
```

#### İç İçe Döngüler

```zdl
for i in 0..3:
    for j in 0..3:
        print("({i},{j})")
```

#### Döngü Kapsamı

Her iterasyon taze bir `Environment`'a sahiptir. Dışarıdaki `var` mutasyona uğrayabilir:

```zdl
var toplam = 0
for i in 1..=10:
    toplam += i
print(toplam)     # → 55
```

---

### Fonksiyonlar

#### Tanımlama

```zdl
fn topla(a, b):
    return a + b

print(topla(3, 4))    # → 7
```

#### Dönüş Yoksa `none`

```zdl
fn selam(ad):
    print("Merhaba, {ad}")

let r = selam("Ali")   # → Merhaba, Ali
print(r)               # → none
```

#### Çoklu Argüman

```zdl
fn coklu(a, b, c, d):
    return a + b + c + d

print(coklu(1, 2, 3, 4))   # → 10
```

#### Fonksiyonlar Birinci Sınıf Vatandaş

```zdl
fn iki_kez_uygula(f, x):
    return f(f(x))

let kare = fn(n): n * n
print(iki_kez_uygula(kare, 3))    # → 81
```

#### Argüman Sayısı Kontrolü

```zdl
fn f(a, b):
    return a + b

f(1, 2, 3)    # RuntimeError: f() takes 2 arguments, got 3
```

---

### Closure ve Lambda

#### Lambda (Anonim Fonksiyon)

```zdl
let kare = fn(n): n * n
print(kare(5))    # → 25

let topla = fn(a, b): a + b
print(topla(3, 4))    # → 7
```

Lambda **tek satırlık** ifadedir — `return` yazmazsın.

#### Closure

```zdl
fn sayac_uret():
    var sayi = 0
    fn artir():
        sayi += 1
        return sayi
    return artir

let c = sayac_uret()
print(c())    # → 1
print(c())    # → 2
print(c())    # → 3

# İki bağımsız closure
let c1 = sayac_uret()
let c2 = sayac_uret()
c1()    # → 1
c1()    # → 2
c2()    # → 1  (bağımsız)
```

#### Higher-Order Functions

```zdl
let sayilar = [1, 2, 3, 4, 5]

print(map(sayilar, fn(n): n * 2))            # → [2, 4, 6, 8, 10]
print(filter(sayilar, fn(n): n > 2))         # → [3, 4, 5]
print(reduce(sayilar, fn(a, b): a + b, 0))   # → 15
```

`map`/`filter` hem `fn` hem `iterable` sırasıyla da çalışır:

```zdl
map(fn(n): n * 2, sayilar)    # aynı sonuç
```

---

### Recursion

```zdl
fn faktoriyel(n):
    if n <= 1:
        return 1
    return n * faktoriyel(n - 1)

print(faktoriyel(5))    # → 120
print(faktoriyel(10))   # → 3628800

fn fib(n):
    if n <= 1:
        return n
    return fib(n - 1) + fib(n - 2)

print(fib(10))    # → 55
```

---

### Pipe Operatörü

`x |> f(a)` ifadesi `f(x, a)`'ya eşdeğerdir. **Pipe, soldaki değeri ilk argüman olarak enjekte eder.**

```zdl
fn topla(a, b):
    return a + b

print(5 |> topla(3))     # → 8  (topla(5, 3))
```

#### Zincirleme

```zdl
fn iki_kat(n):
    return n * 2

fn buyuk_mu(n):
    return n > 10

let sonuc = 10 |> iki_kat |> buyuk_mu
print(sonuc)    # → true
```

#### Koleksiyonlarla

```zdl
let sonuc = [1, 2, 3, 4, 5]
    |> filter(fn(n): n % 2 == 0)
    |> map(fn(n): n * n)
print(sonuc)    # → [4, 16]
```

#### Neden Pipe?

```python
# Python — sağdan sola oku
result = list(map(lambda n: n * 2, filter(lambda n: n > 2, [1,2,3,4])))
```

```zdl
# ZDL — soldan sağa oku
let result = [1, 2, 3, 4]
    |> filter(fn(n): n > 2)
    |> map(fn(n): n * 2)
```

---

### Koleksiyonlar

#### List

```zdl
let sayilar = [1, 2, 3, 4, 5]
let karisik = [1, "iki", true, none, [1, 2]]
let bos = []

print(sayilar[0])      # → 1
print(sayilar[-1])     # → 5  (sondan)

var lst = [1, 2, 3]
lst[1] = 99
print(lst)    # → [1, 99, 3]
```

**Metodlar:**

| Metod | Örnek | Sonuç |
|-------|-------|-------|
| `append(x)` | `lst.append(4)` | Sona ekler |
| `pop()` | `lst.pop()` | Son elemanı çıkarır |
| `pop(i)` | `lst.pop(0)` | i. elemanı çıkarır |
| `insert(i, x)` | `lst.insert(0, 99)` | i. konuma ekler |
| `remove(x)` | `lst.remove(2)` | İlk 2'yi siler |
| `index(x)` | `lst.index(3)` | 3'ün indeksi |
| `sort()` | `lst.sort()` | Yerinde sıralar |
| `reverse()` | `lst.reverse()` | Yerinde tersine çevirir |
| `clear()` | `lst.clear()` | Boşaltır |
| `copy()` | `lst.copy()` | Kopya döner |

#### Dict

```zdl
let kullanici = {"ad": "Ali", "yas": 25, "sehir": "İstanbul"}
print(kullanici["ad"])       # → Ali
print(kullanici["yas"])      # → 25

var d = {"a": 1}
d["b"] = 2
d["a"] = 100
print(d)    # → {"a": 100, "b": 2}
```

**Metodlar:**

| Metod | Örnek | Sonuç |
|-------|-------|-------|
| `keys()` | `d.keys()` | Anahtar listesi |
| `values()` | `d.values()` | Değer listesi |
| `items()` | `d.items()` | `[k, v]` çiftleri |
| `get(k)` | `d.get("a")` | Değer veya `none` |
| `get(k, default)` | `d.get("x", 0)` | Yoksa default |
| `pop(k)` | `d.pop("a")` | Çıkarır |
| `update(other)` | `d.update({"c": 3})` | Birleştirir |
| `clear()` | `d.clear()` | Boşaltır |
| `copy()` | `d.copy()` | Kopya |

#### Tuple

```zdl
let nokta = (3, 4)
print(nokta[0])     # → 3
print(nokta[1])     # → 4
print(len(nokta))   # → 2

(42,)     # → tuple (42,)
(42)      # → int 42 (virgül yok!)
()        # → boş tuple
```

**Tuple immutable** — değiştirilemez.

**Pattern matching'de** tuple ve list aynı pattern ile eşleşir:

```zdl
match (1, 2):
    case [a, b]:
        print("eşleşti: {a}, {b}")
```

#### Silme — `del`

```zdl
var x = 5
del x

var lst = [10, 20, 30, 40]
del lst[1]           # → [10, 30, 40]

var d = {"a": 1, "b": 2}
del d["a"]           # → {"b": 2}
```

`del a, b, c` çoklu silme de çalışır.

---

### Comprehension

```zdl
# Kareler
let kareler = [x * x for x in 0..5]
print(kareler)    # → [0, 1, 4, 9, 16]

# Filtre
let ciftler = [x for x in 0..10 if x % 2 == 0]
print(ciftler)    # → [0, 2, 4, 6, 8]

# Metod çağrısı
let kelimeler = ["hi", "world", "zdl"]
let buyukler = [w.upper() for w in kelimeler]
print(buyukler)    # → ["HI", "WORLD", "ZDL"]
```

Sözdizimi: `[ifade for değişken in iterable if koşul]`

---

### Slicing

#### String Slicing

```zdl
let s = "merhaba dünya"
print(s[0:7])      # → "merhaba"
print(s[:7])       # → "merhaba"
print(s[8:])       # → "dünya"
print(s[-5:])      # → "dünya"
print(s[::-1])     # → ters
print(s[::2])      # → 2'şer atla
print(s[1:7:2])    # → baş, bitiş, adım
```

#### List Slicing

```zdl
let nums = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
print(nums[2:5])      # → [2, 3, 4]
print(nums[:3])       # → [0, 1, 2]
print(nums[-3:])      # → [7, 8, 9]
print(nums[::-1])     # → [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]
print(nums[::2])      # → [0, 2, 4, 6, 8]
```

Slice **her zaman yeni liste** döner.

---

### Pattern Matching

ZDL'nin **imza özelliği**.

#### Literal Pattern

```zdl
fn siniflandir(n):
    match n:
        case 0:
            return "sıfır"
        case 1:
            return "bir"
        case _:
            return "başka"
```

#### Wildcard (`_`)

```zdl
match x:
    case _:
        print("her şey")
```

`_` her şeyi eşler, **bind etmez**.

#### Bind Pattern (`x`)

```zdl
match x:
    case n:
        print("değer: {n}")
```

`n` herhangi bir isim → değeri **bağlar**.

#### Range Pattern

```zdl
fn hava(t):
    match t:
        case 0..15:
            return "soğuk"
        case 15..=25:
            return "ılıman"
        case _:
            return "sıcak"
```

- `1..10` — exclusive (10 hariç)
- `1..=10` — inclusive (10 dahil)

#### Or Pattern (`|`)

```zdl
match n:
    case 1 | 2 | 3:
        print("küçük")
    case 4 | 5 | 6:
        print("orta")
    case _:
        print("büyük")
```

#### Guard

```zdl
match x:
    case n if n > 10:
        print("büyük: {n}")
    case n:
        print("küçük: {n}")
```

#### List Pattern (Destructuring)

```zdl
match [1, 2, 3]:
    case [a, b, c]:
        print("üçlü: {a}, {b}, {c}")
    case [a, b]:
        print("ikili: {a}, {b}")
```

#### List + Rest

```zdl
match [1, 2, 3, 4, 5]:
    case [first, *rest]:
        print("ilk: {first}, kalan: {rest}")
# → ilk: 1, kalan: [2, 3, 4, 5]
```

`*rest` sıfır veya daha fazla eleman yakalar.

#### Nested Pattern

```zdl
match [1, [2, 3]]:
    case [a, [b, c]]:
        print("a={a}, b={b}, c={c}")
```

#### Dict Pattern

```zdl
match {"ad": "Ali", "yas": 25}:
    case {"ad": n, "yas": y}:
        print("{n}, {y} yaşında")
# → Ali, 25 yaşında
```

#### Match + Return

```zdl
fn deger_bicimle(v):
    match v:
        case 0:
            return "sıfır"
        case 1..10:
            return "küçük"
        case _:
            return "büyük"
```

---

### Sınıflar

#### Basit Sınıf

```zdl
class Nokta:
    fn __init__(self, x, y):
        self.x = x
        self.y = y
    fn toplam(self):
        return self.x + self.y

let p = Nokta(3, 4)
print(p.x)         # → 3
print(p.y)         # → 4
print(p.toplam())  # → 7
```

#### `__init__` — Constructor

```zdl
class Kutu:
    fn __init__(self, deger):
        self.deger = deger

let b = Kutu(10)
print(b.deger)    # → 10
```

`__init__` yoksa: `Kutu()` argümansız çağrılır.

#### Instance Attribute Atama

```zdl
class Sayac:
    fn __init__(self):
        self.sayi = 0
    fn artir(self):
        self.sayi += 1
        return self.sayi

let c = Sayac()
print(c.artir())    # → 1
print(c.artir())    # → 2
```

#### Metod Chaining

```zdl
class Builder:
    fn __init__(self):
        self.parcalar = []
    fn ekle(self, s):
        self.parcalar = self.parcalar + [s]
        return self
    fn birlestir(self):
        return "-".join(self.parcalar)

let b = Builder()
print(b.ekle("a").ekle("b").ekle("c").birlestir())
# → a-b-c
```

#### `__str__` — String Temsili

```zdl
class Kisi:
    fn __init__(self, ad):
        self.ad = ad
    fn __str__(self):
        return "Kisi({self.ad})"

let ali = Kisi("Ali")
print(ali)               # → Kisi(Ali)
print("kişi: {ali}")     # → kişi: Kisi(Ali)
```

`print()` **ve** string interpolation `__str__`'ü çağırır.

#### Bağımsız Instance'lar

```zdl
let c1 = Sayac()
let c2 = Sayac()
c1.artir()
c1.artir()
c2.artir()
print(c1.sayi)    # → 2
print(c2.sayi)    # → 1
```

#### Metodu Değer Olarak

```zdl
let f = c1.artir    # BoundMethod
print(f())          # → 3
print(f())          # → 4
```

#### v0.2.0 ile Gelenler

- ✅ Kalıtım (`class B(A):`), `super()` ve tekli MRO
- ✅ Class-level `let`/`var`, `static fn`, `class fn`, `pub fn`
- ✅ `property` getter/setter blokları

(Bkz. [v0.2.0 — Yeni Özellikler](#v020--yeni-özellikler))

---

### Hata Yönetimi

ZDL iki tür hata ayırır:

| Tür | Kaynak | Yakalanır? |
|-----|--------|------------|
| **Veri hatası** | `throw`, `assert`, `int("x")`, `1 / 0`, `liste[99]`, olmayan dosya | ✅ `catch` yakalar |
| **Programlama hatası** | Tanımsız isim, sabite atama, yanlış argüman sayısı, sonsuz özyineleme | ❌ Program durur (satır + işaretçi + `Hint` gösterilir) |

**Bu ayrım bilinçlidir** — programlama hataları gizlenmemeli, düzeltilmelidir.
v0.2.0'dan itibaren her iki tür de kaynak satırı ve kolon işaretçisiyle
gösterilir; tanımsız isimlerde yakın isim önerisi (`Hint`) eklenir.

#### `throw`

```zdl
fn bol(a, b):
    if b == 0:
        throw ValueError("sıfıra bölme")
    return a / b

try:
    bol(10, 0)
catch ValueError as e:
    print("yakalandı: {e}")    # → yakalandı: sıfıra bölme
```

#### `try / catch / finally`

```zdl
try:
    print("çalışıyor")
    throw ValueError("hata")
catch ValueError as e:
    print("yakalandı: {e}")
finally:
    print("temizlik")
```

`finally` **her durumda** çalışır.

#### `catch` Varyantları

```zdl
# 1. Tip + binding
try:
    throw ValueError("mesaj")
catch ValueError as e:
    print(e)

# 2. Tip, binding yok
try:
    throw ValueError("mesaj")
catch ValueError:
    print("ValueError yakalandı")

# 3. Türsüz catch (bütün veri hataları)
try:
    throw RuntimeError("mesaj")
catch:
    print("herhangi bir hata")
```

#### Re-raise

```zdl
try:
    try:
        throw ValueError("iç")
    catch ValueError as e:
        print("iç: {e}")
        throw RuntimeError("dış")    # yeniden fırlat
catch RuntimeError as e:
    print("dış: {e}")
```

Dış `catch` **tip uyuşmazsa** re-raise otomatik olur:

```zdl
try:
    try:
        throw ValueError("iç")
    catch TypeError:           # tip uyuşmaz
        print("çalışmaz")
catch:
    print("dış yakalar")
```

#### Hata Sınıfları

`ValueError`, `TypeError`, `RuntimeError`, `KeyError`, `IndexError`, `ZeroDivisionError`,
`OverflowError`, `RangeError`, `AssertionError`, `EOFError`, `OSError`, `FileNotFoundError`
(`OSError` bunu da yakalar). Hepsi `Error`'dan türer; `class Hatam(ValueError):` ile kendi
sınıfını yazabilirsin. Yerleşik hatalarda `as e` mesaj metnini, kendi sınıfında nesneyi verir.

---

## Standart Kütüphane

`math`, `random`, `time`, `os`, `sys`, `json` ve builtin'ler doğrudan erişilebilir; öteki
kütüphaneler [`import` ister](#i̇çe-aktarılan-kütüphaneler); kendi `.zd` dosyalarını
`import` ile de yükleyebilirsin ([v0.2.0 — Yeni Özellikler](#v020--yeni-özellikler)).

### Builtin Fonksiyonlar

| Fonksiyon | Açıklama | Örnek |
|-----------|----------|-------|
| `print(...)` | Yazdır | `print("hi", "there")` |
| `len(x)` | Uzunluk | `len([1,2,3])` → `3` |
| `str(x)` | String'e çevir | `str(42)` → `"42"` |
| `int(x)` | Int'e çevir | `int("42")` → `42` |
| `float(x)` | Float'a çevir | `float("3.14")` → `3.14` |
| `bool(x)` | Bool'a çevir | `bool(0)` → `false` |
| `range(...)` | Range üret | `range(5)` |
| `sum(x)` | Toplam | `sum([1,2,3])` → `6` |
| `sorted(x)` | Sıralı kopya | `sorted([3,1,2])` |
| `reversed(x)` | Ters kopya | `reversed([1,2,3])` |
| `enumerate(x)` | `[i, v]` çiftleri | `enumerate(["a","b"])` |
| `zip(a, b)` | Paralel eşleştir | `zip([1,2], ["a","b"])` |
| `any(x)` | Herhangi biri true mu? | `any([false, true])` |
| `all(x)` | Hepsi true mu? | `all([true, true])` |
| `map(fn, x)` | Dönüştür | `map(fn(n): n*2, [1,2])` |
| `filter(fn, x)` | Filtrele | `filter(fn(n): n>1, [1,2])` |
| `reduce(fn, x, init)` | İndirge | `reduce(fn(a,b): a+b, [1,2], 0)` |
| `open(path, mode)` | Dosya aç (`r`, `w`, `a`, ...) | `open("a.txt", "w")` |
| `input(soru)` | Kullanıcıdan metin al | `int(input("Yaş: "))` |
| `type(x)`, `isinstance(x, T)` | Tür | `isinstance(5, (int, float))` |
| `list`, `tuple`, `dict`, `set` | Dönüştür | `list(0..3)` |
| `min`, `max` | En küçük / büyük | `max(liste, key=len)` |
| `abs`, `round` | Mutlak değer, yuvarla | `round(2.567, 1)` |
| `ord`, `chr` | Karakter ↔ kod | `ord("a")` |

### `math` Modülü

Hazır gelir; `import math`, `from math import sqrt` ve `import math.stats as st` de çalışır.
Python'un `math` modülündeki bütün isimler vardır.

| Grup | İsimler |
|------|---------|
| Sabitler | `pi`, `e`, `tau`, `inf`, `nan`, `phi` (altın oran) |
| Kök, üs, logaritma | `sqrt`, `cbrt`, `isqrt`, `pow`, `exp`, `exp2`, `expm1`, `log`, `log2`, `log10`, `log1p` |
| Trigonometri | `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `atan2`, `degrees`, `radians` |
| Hiperbolik | `sinh`, `cosh`, `tanh`, `asinh`, `acosh`, `atanh` |
| Yuvarlama, kalan | `floor`, `ceil`, `trunc`, `round`, `abs`, `fabs`, `fmod`, `modf`, `remainder`, `copysign` |
| Toplam, uzaklık | `fsum`, `prod`, `sumprod`, `dist`, `hypot`, `fma` |
| Sayma | `factorial`, `comb`, `perm`, `gcd`, `lcm` |
| Özel fonksiyonlar | `gamma`, `lgamma`, `erf`, `erfc` |
| Ondalık sayılar | `isclose`, `isfinite`, `isinf`, `isnan`, `ulp`, `nextafter`, `frexp`, `ldexp` |

**Python'un `math` modülünde olmayanlar:**

| Fonksiyon | Açıklama |
|-----------|----------|
| `math.min(...)`, `math.max(...)` | En küçük / en büyük: `min(3, 1)` veya `min([3, 1])` |
| `math.is_prime(n)` | Asal mı? 3,3 × 10²⁴'e kadar kesin, üstünde yanılma olasılığı yok denecek kadar az |
| `math.primes(n)`, `math.next_prime(n)` | n'ye kadar (dahil) asallar; n'den sonraki asal |
| `math.factorize(n)`, `math.divisors(n)` | `{2: 3, 3: 2, 5: 1}`; bölenler |
| `math.fib(n)`, `math.digits(n, taban)` | n. Fibonacci; basamak listesi (taban varsayılan 10) |
| `math.clamp(x, alt, ust)`, `math.sign(x)` | Aralığa sıkıştır; işaret (-1, 0, 1) |
| `math.lerp(a, b, t)` | a ile b arasında t oranındaki değer |
| `math.remap(x, a1, a2, b1, b2)` | x'i bir aralıktan diğerine taşır |

| Alt modül | Fonksiyonlar |
|-----------|--------------|
| `math.stats` | `mean`, `median`, `mode`, `variance`, `stdev` (örneklem, n−1), `quantile(veri, q)`, `correlation(x, y)` |
| `math.matrix` | `identity(n)`, `transpose`, `add`, `mul`, `det`, `inverse`, `solve(A, b)`, `dot`, `cross` |
| `math.calculus` | `derivative(f, x)`, `integrate(f, a, b)`, `root(f, a, b)` — yaklaşık sonuç verir |

```zdl
print(math.stats.median([3, 1, 2]))                    # 2
print(math.matrix.solve([[2, 1], [1, 3]], [5, 10]))    # [1, 3]
print(math.calculus.integrate(fn(x): x ** 2, 0, 3))    # yaklaşık 9
```

Tam sayılı matrislerde `det`, `inverse` ve `solve` hesabı kesirle yapılır, yuvarlama hatası
birikmez. `root` için f(a) ile f(b) ters işaretli olmalıdır.

### `random` Modülü

| Fonksiyon | Açıklama |
|-----------|----------|
| `random.random()` | `[0, 1)` arası float |
| `random.randint(a, b)` | `[a, b]` arası int (dahil) |
| `random.randrange(...)` | `range()` gibi ama rastgele |
| `random.choice(seq)` | Diziden rastgele seç |
| `random.uniform(a, b)` | `[a, b]` arası float |
| `random.shuffle(lst)` | Listeyi karıştır (in-place) |
| `random.sample(seq, k)` | k elemanlık örnek |
| `random.seed(n)` | Tohum (deterministik) |

### `time` Modülü

| Fonksiyon | Açıklama |
|-----------|----------|
| `time.now()` | Unix timestamp (float) |
| `time.time()` | Alias |
| `time.sleep(sec)` | Uyu (float saniye) |
| `time.perf_counter()` | Yüksek çözünürlüklü sayaç |
| `time.perf()` | `perf_counter` alias |

### `os` Modülü (v0.2.0)

| Fonksiyon | Açıklama |
|-----------|----------|
| `os.getcwd()` / `os.listdir(path)` | Çalışma dizini / dizin içeriği |
| `os.mkdir(path)` / `os.remove(path)` / `os.rename(a, b)` | Dosya sistemi işlemleri |
| `os.path.exists(p)` / `isfile(p)` / `isdir(p)` | Yol kontrolleri |
| `os.path.join(a, b)` / `basename(p)` / `dirname(p)` | Yol yardımcıları |
| `os.path.abspath(p)` / `splitext(p)` / `getsize(p)` / `getmtime(p)` / `expanduser(p)` | Tam yol, uzantı, boyut, değişme zamanı, `~` |
| `os.makedirs(path)` / `os.rmdir(path)` / `os.chdir(path)` | İç içe klasör oluştur / boş klasörü sil / dizin değiştir |
| `os.walk(path)` | `[klasör, alt klasörler, dosyalar]` listesi |
| `os.getenv(ad)` / `os.cpu_count()` / `os.getpid()` / `os.name` / `os.sep` | Sistem bilgisi |
| `os.environ` | Ortam değişkenleri sözlüğü |

### `sys` Modülü (v0.2.0)

| Üye | Açıklama |
|-----|----------|
| `sys.argv` | Komut satırı argümanları |
| `sys.platform` / `sys.version` | Platform ve Python sürümü |
| `sys.exit(code)` | Programı koduyla sonlandır |
| `sys.read_input()` | Standart girdinin tamamı |
| `sys.print_error(...)` | Hata akışına yazdır |

### `json` Modülü (v0.2.0)

| Fonksiyon | Açıklama |
|-----------|----------|
| `json.parse(text)` | JSON metnini ZDL değerine çevir |
| `json.stringify(value)` | ZDL değerini JSON metnine çevir |

`{` karakteri string interpolation başlattığı için JSON metinlerinde süslü
parantezler kaçırılır: `json.parse('{{"x": 42}}')`.

### İçe Aktarılan Kütüphaneler

Aşağıdakiler kullanılmadan önce `import` ister (`import regex`, `import regex as r`,
`from decimals import Decimal`) ve yalnızca o zaman yüklenir. Aynı adlı kendi `.zd` dosyan
varsa o alınır. Çalışır örnekler: `examples/lib_*.zd`.

```zdl
import regex
import dates
from decimals import Decimal

print(regex.find(r"\d{4}", "yıl 2026"))                    # 2026
print(dates.Date(2026, 12, 26) + dates.Duration(days=7))   # 2027-01-02
print(Decimal("0.1") + Decimal("0.2"))                     # 0.3
```

`r"..."` ham metindir: `\` ve `{` olduğu gibi kalır; desen yazarken bunu kullan.

**Metin ve zaman**

| Kütüphane | Python'daki adı | İçindekiler |
|---|---|---|
| `regex` | `re` | `find`, `match` (baştan), `full` (tamamı), `test`, `find_all`, `replace(desen, yeni, metin)`, `split`, `escape`; sonuç `Match`: `.text`, `.start`, `.end`, `.groups`, `.names` |
| `letters` | `string` | `lower`, `upper`, `all`, `digits`, `hex_digits`, `octal_digits`, `punctuation`, `whitespace`, `printable` |
| `paragraph` | `textwrap` | `wrap(metin, genişlik)`, `fill`, `shorten`, `indent`, `dedent` |
| `compare` | `difflib` | `ratio`, `closest(kelime, liste)`, `lines`, `unified` |
| `unicode` | `unicodedata` | `name`, `char`, `category`, `normalize`, `strip_accents` |
| `dates` | `datetime` | `Date`, `DateTime`, `Duration`, `today`, `now`, `parse(metin, biçim)`, `from_timestamp` |
| `timezones` | `zoneinfo` | `now("Asia/Baku")`, `convert(zaman, dilim)`, `offset`, `exists`, `names` |
| `calendar` | `calendar` | `is_leap`, `days_in_month`, `weekday` (1 = pazartesi), `weeks`, `month_text`, `year_text`, `month_names`, `day_names` |

**Veri ve fonksiyon**

| Kütüphane | Python'daki adı | İçindekiler |
|---|---|---|
| `containers` | `collections` | `Counter`, `DefaultDict(list)`, `Queue` (`add`, `add_first`, `take`, `take_last`, `rotate`) |
| `priority` | `heapq` | `PriorityQueue` (`add(öğe, öncelik)`, `take`, `peek`), `smallest(liste, n)`, `largest` |
| `binsearch` | `bisect` | `find` (yoksa -1), `insert`, `first_place`, `last_place`; liste sıralı olmalıdır |
| `sequences` | `itertools` | `chain`, `product`, `permutations`, `combinations`, `combinations_with_repeat`, `accumulate`, `group_by`, `chunks`, `pairs`, `cycle(liste, n)`, `zip_longest`, `take_while`, `drop_while`; hepsi liste döner |
| `functions` | `functools` | `partial`, `compose`, `cached` (dekoratör) |
| `operators` | `operator` | `add`, `subtract`, `multiply`, `divide`, `floor_divide`, `remainder`, `power`, `negate`, `equal`, `not_equal`, `less`, `less_equal`, `greater`, `greater_equal`, `contains`, `item`, `attribute`, `method` |

**Dosya ve veri biçimi**

| Kütüphane | Python'daki adı | İçindekiler |
|---|---|---|
| `paths` | `pathlib` | `Path` (`/` ile birleşir; `read`, `write`, `list`, `find`, `make_dir`, `delete` ...), `current`, `home` |
| `folders` | `shutil` | `copy`, `move`, `delete_all` (klasörü içindekilerle, geri dönüşsüz siler), `disk_space`, `find_program` |
| `finder` | `glob` | `find("**/*.zd", klasör)`, `matches(ad, desen)` |
| `tempfiles` | `tempfile` | `TempFolder` (`with` bitince silinir), `file`, `folder` |
| `textbuffer` | `io` | `create(metin)`: bellekteki dosya |
| `csv` | `csv` | `read`, `write`, `parse`, `stringify`, `read_dicts`, `parse_dicts` |
| `ini` | `configparser` | `read`, `write`, `parse`, `stringify` |
| `toml` | `tomllib` | `read`, `write`, `parse`, `stringify` (Python 3.10'da TOML'un bir kısmı) |
| `xml` | `xml.etree` | `read`, `write`, `parse`, `stringify`, `Element` (`.tag`, `.text`, `.attributes`, `.children`, `find`, `find_all`, `add`) |
| `gzip` | `gzip` | `read`, `write`, `pack(dosya, hedef)`, `unpack` |
| `compression` | `zlib` | `compress` (base64 metni döner), `decompress`, `crc32` |
| `ziparchive` | `zipfile` | `create(arşiv, yollar)`, `add`, `names`, `read`, `extract` |
| `tararchive` | `tarfile` | `create`, `names`, `read`, `extract` |

**Sayı ve güvenlik**

| Kütüphane | Python'daki adı | İçindekiler |
|---|---|---|
| `stats` | `statistics` | `mean`, `median`, `median_low`, `median_high`, `mode`, `modes`, `geometric_mean`, `harmonic_mean`, `variance`, `stdev`, `population_variance`, `population_stdev`, `quantiles`, `correlation`, `covariance`, `linear_fit` |
| `decimals` | `decimal` | `Decimal` (`round` yarımı yukarı yuvarlar, `sqrt`), `set_precision` |
| `fractions` | `fractions` | `Fraction` (`numerator`, `denominator`, `simplest`) |
| `complex` | `cmath` | `Complex` (`real`, `imag`, `phase`, `conjugate`), `from_polar`, `sqrt`, `exp`, `log`, `sin`, `cos`, `tan` |
| `hashing` | `hashlib` | `sha256`, `sha512`, `sha3_256`, `blake2b`, `sha1`, `md5`, `file(yol)`; `md5` ve `sha1` güvenlik için kullanılmaz |
| `signing` | `hmac` | `sign(anahtar, metin)`, `verify(anahtar, metin, imza)` |
| `secrets` | `secrets` | `token`, `url_token`, `number`, `choice`, `password`, `equal` |
| `encoding` | `base64` | `to_base64`, `from_base64`, `to_base32`, `from_base32`, `to_hex`, `from_hex` |

**Sistem ve araçlar**

| Kütüphane | Python'daki adı | İçindekiler |
|---|---|---|
| `commands` | `subprocess` | `run(["git", "status"])`, `shell("...")`; `Result`: `.ok`, `.code`, `.output`, `.errors` |
| `computer` | `platform` | `system`, `release`, `version`, `machine`, `name`, `description`, `cpu_count` |
| `options` | `argparse` | `Options` (`argument`, `option`, `flag`, `parse(sys.argv[1:])`) |
| `logs` | `logging` | `debug`, `info`, `warning`, `error`, `critical`, `set_level`, `to_file` |
| `password` | `getpass` | `ask` (yazılan görünmez), `user_name` |
| `pretty` | `pprint` | `show(değer, width=80)`, `format` |
| `colors` | `colorama` | `black`, `red`, `green`, `yellow`, `blue`, `magenta`, `cyan`, `white`; arka plan: `on_black`, `on_red`, `on_green`, `on_yellow`, `on_blue`, `on_magenta`, `on_cyan`, `on_white`; `bold`, `dim`, `italic`, `underline`, `reverse`; `enable`, `remove` |
| `stopwatch` | `timeit` | `Stopwatch` (`elapsed`, `restart`), `measure(fn, times=1)` |
| `web` | `urllib` | `get`, `post(url, data=, json=)`, `download(url, yol)`, `parse`, `query`, `join`, `encode`, `decode`; `Response`: `.ok`, `.status`, `.text`, `.headers`, `json()` |

**Pencere ve çizim**

| Kütüphane | Python'daki adı | İçindekiler |
|---|---|---|
| `gui` | `tkinter` | `Window` (`title`, `size`, `canvas`, `button`, `label`, `entry`, `after`, `update`, `run`, `close`), `Canvas` (`line`, `rectangle`, `oval`, `text`, `clear`), `Button` (`invoke`), `Label`, `Entry` (`text`, `set_text`, `value`, `set_value`), `config`, `pack`, `grid`, `destroy` |

`gui` Python'da `tkinter` gerektirir: CPython ve PyInstaller tek dosya paketinde çalışır; `_tkinter` içermeyen PyPy / `zdl-fast` paketinde `import gui` hatası verir. Ekran olmayan (headless) ortamda pencere açılamaz.

```zdl
import gui

let pencere = gui.Window("Merhaba", 400, 300)
let tuval = pencere.canvas()
tuval.rectangle(20, 20, 180, 120, fill="skyblue")
tuval.text(30, 150, "ZDL çizimi")
var say = 0
fn tikla():
    say += 1
    pencere.title("Tıklama: {say}")
pencere.button("Bas", on_click=tikla)
pencere.run()
```

ZDL'de bayt türü yoktur; dosya, özet ve sıkıştırma kütüphaneleri UTF-8 metinle çalışır.
`commands.shell` metnine ve `folders.delete_all` yoluna kullanıcıdan gelen değeri denetlemeden verme.

### Dosya Nesnesi (`open`)

`open(path, mode)` bir dosya nesnesi döndürür: `.read()`, `.readline()`,
`.readlines()`, `.write(s)`, `.close()`. `with open(...) as f:` dosyayı kendisi kapatır; `with` kullanmazsan `close()` çağır.

---

## REPL

```bash
zdl
```

```
ZDL 0.6.0 — ZeroDay Language
Etkileşimli kabuk. Çıkış için .quit veya Ctrl+D

>>> let x = 5
>>> x + 3
8
>>> if x > 0:
... print("pozitif")
... 
pozitif
>>> .vars
  let x = 5
>>> .quit
```

### Özellikler

- **Auto-indent** — `:` sonrası otomatik 4 boşluk
- **Blok completion** — boş satır bloğu bitirir
- **Sonuç bastırma** — son ifade sonucu ekrana basılır
- **Ctrl+C** — bloğu iptal eder, REPL'den atmaz
- **Ctrl+D** — çıkış

### Dot Komutları

| Komut | Açıklama |
|-------|----------|
| `.help` | Yardım |
| `.vars` | Kullanıcı değişkenlerini listele |
| `.reset` | Değerlendiriciyi sıfırla |
| `.clear` | Bekleyen bloğu temizle |
| `.quit` | Çıkış |

### Kalıcı Ortam

Aynı `Evaluator` tüm oturum boyunca yaşar — `let`, `fn`, `class` tanımları hatırlanır. `.reset` ile sıfırlanır.

### Geliştirme ve Kitabxana Komutları

| Komut | Açıklama |
|-------|----------|
| `zdl run file.zd [args...]` | Programı çalıştır (`zdl file.zd` kısa yolu) |
| `zdl check file.zd...` | Çalıştırmadan sözdizimi + tanımsız isim kontrolü |
| `zdl test [path]` | `unittest` + `.zd` test dosyalarını çalıştır |
| `zdl fmt file.zd [--check]` | Girintiyi 4 boşluğa normalize et |
| `zdl lsp` | Editörler için dil sunucusu (stdio) |
| `zdl pack <dir>` | `.zdlib` ZIP paketi oluştur (içinde `SHA256SUMS`, yanında `.zdlib.sha256`) |
| `zdl add github:user/repo@1.2.0` | Sabit sürümden paket ekle (`zdl.lock` + SHA256 doğrulaması) |
| `zdl install` / `remove` / `list` / `publish` | Bağımlılık yönetimi |

Dış paket örneği: [`zdui`](https://github.com/DerdliAsiq/zdui) — `zdl add github:DerdliAsiq/zdui@0.1.0`
ile kurulan, `gui` köprüsü üstündeki tkinter tabanlı pencere/çizim paketi (hesap makinesi örneğiyle).

Ayrıntılar: [SPEC.md](SPEC.md) §11–12 ve [INSTALL.md](INSTALL.md).

---

## Örnek Programlar

### Faktöriyel

```zdl
fn faktoriyel(n):
    if n <= 1:
        return 1
    return n * faktoriyel(n - 1)

print("5! = {faktoriyel(5)}")     # → 5! = 120
print("10! = {faktoriyel(10)}")   # → 10! = 3628800
```

### Fibonacci

```zdl
fn fib(n):
    if n <= 1:
        return n
    return fib(n - 1) + fib(n - 2)

for i in 0..=10:
    print("fib({i}) = {fib(i)}")
```

### Todo List (OOP)

```zdl
class TodoList:
    fn __init__(self):
        self.items = []
    fn ekle(self, gorev):
        self.items.append({"gorev": gorev, "tamam": false})
        return self
    fn tamamla(self, idx):
        self.items[idx]["tamam"] = true
        return self
    fn liste(self):
        for i, item in enumerate(self.items):
            let durum = "[x]" if item["tamam"] else "[ ]"
            print("{durum} {i}: {item[\"gorev\"]}")

let todo = TodoList()
todo.ekle("ZDL öğren").ekle("Proje yaz").ekle("Test et")
todo.tamamla(0)
todo.tamamla(2)
todo.liste()
```

### Banka Hesabı

```zdl
class Hesap:
    fn __init__(self, sahip, bakiye):
        self.sahip = sahip
        self.bakiye = bakiye
    fn yatir(self, miktar):
        if miktar <= 0:
            throw ValueError("pozitif miktar gerekli")
        self.bakiye += miktar
        return self
    fn cek(self, miktar):
        if miktar > self.bakiye:
            throw ValueError("yetersiz bakiye: {self.bakiye}")
        self.bakiye -= miktar
        return self
    fn __str__(self):
        return "Hesap({self.sahip}, {self.bakiye})"

let h = Hesap("Ali", 1000)
h.yatir(500).cek(200)
print(h)    # → Hesap(Ali, 1300)

try:
    h.cek(5000)
catch ValueError as e:
    print("Hata: {e}")
```

### Asal Sayılar

```zdl
fn asal_mi(n):
    if n < 2:
        return false
    for i in 2..n:
        if n % i == 0:
            return false
    return true

let asallar = [n for n in 0..=30 if asal_mi(n)]
print(asallar)    # → [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
```

### Dosya Uzantısı Ayırıcı

```zdl
fn uzanti(dosya):
    match dosya:
        case s if s.endswith(".zd"):
            return "ZDL kaynak"
        case s if s.endswith(".py"):
            return "Python kaynak"
        case s if s.endswith(".md"):
            return "Markdown"
        case _:
            return "bilinmiyor"

print(uzanti("main.zd"))      # → ZDL kaynak
print(uzanti("script.py"))    # → Python kaynak
```

---

## Mimari

ZDL programı çalıştırmadan önce Python bytecode'una **derler**:

```
Kaynak (.zd) ─▶ Lexer ─▶ Parser ─▶ ZDL AST ─▶ Compiler ─▶ Python bytecode ─▶ çalışma
                                                                │
                                         PyPy varsa sık çalışan kısımlar makine koduna çevrilir
```

### 6 Katman

**1. Lexer** (`zdl/lexer.py`)

Kaynak metni **token**'lara böler. Girinti (INDENT/DEDENT) Python gibi
işlenir. `3.14` vs `3..5` ayrımı burada çözülür.

```
"let x = 42\n"  →  [LET, IDENT('x'), ASSIGN, INT(42), NEWLINE]
```

**2. Parser** (`zdl/parser.py`)

Token'ları **AST**'ye (Abstract Syntax Tree) çevirir. Öncelik tablosu
+ özyinelemeli iniş.

```
[LET, IDENT('x'), ASSIGN, INT(42)]
    ↓
LetStmt(name='x', value=IntLit(42))
```

**3. AST** (`zdl/ast_nodes.py`)

Soyut sözdizimi ağacı düğümleri. Her düğüm
`line`/`col` bilgisi taşır (hata mesajları için).

**4. Compiler** (`zdl/compiler.py`)

ZDL AST'sini Python AST'sine çevirir. Kapsam, gölgeleme ve `let` değişmezliği burada,
program çalışmadan çözülür.

**5. Çalışma zamanı** (`zdl/runtime.py`, `zdl/evaluator.py`)

Yerleşik fonksiyonlar, hata mesajları ve modül yükleme. ZDL fonksiyonları ve sınıfları gerçek
Python fonksiyonları ve sınıflarıdır.

**6. REPL** (`zdl/repl.py`)

Etkileşimli kabuk — aynı `Evaluator` nesnesini oturum boyunca kullanır.

### Dosya Yapısı

```
zdl-lang/
├── zdl/
│   ├── __init__.py         # versiyon
│   ├── tokens.py           # Token tipleri
│   ├── lexer.py            # Metin → Token
│   ├── ast_nodes.py        # AST düğümleri
│   ├── parser.py           # Token → AST
│   ├── compiler.py         # AST → Python bytecode
│   ├── evaluator.py        # Derlenmiş programı çalıştırır, modülleri yükler
│   ├── runtime.py          # Çalışma zamanı: nesneler, yerleşikler, hata çevirisi
│   ├── errors.py           # Hata sınıfları
│   ├── repl.py             # Etkileşimli kabuk
│   ├── cli.py              # Komut satırı arayüzü
│   ├── stdlib.py           # open, os, sys, json (v0.2.0)
│   ├── checker.py          # Kapsam analizi (`zdl check`)
│   ├── formatter.py        # `zdl fmt`
│   ├── mathlib.py          # Yerleşik `math` modülü
│   ├── lsp.py              # Dil sunucusu (`zdl lsp`)
│   ├── packages.py         # `.zdlib` paket yöneticisi (SHA256SUMS doğrulaması)
│   ├── libs/               # import ile alınan 45 dahili kütüphane (gui dahil)
│   ├── project.py          # Proje kökü
│   ├── toml_lite.py        # zdl.toml okuma/yazma
│   └── __main__.py         # `python -m zdl` için
├── examples/               # Örnek .zd dosyaları (phase2–24, lib_*.zd, tahmin.zd, utils.zd)
├── tests/                  # unittest regresyon paketi
├── benchmarks/             # ZDL ve Python hız karşılaştırması
├── scripts/                # Paket ve kurulum programı betikleri
├── vscode-extension/       # VS Code uzantısı (kurulum: INSTALL.md §5)
├── zdl.spec                # PyInstaller tek dosya spec
├── main.py                 # Geriye dönük uyumluluk
├── pyproject.toml          # Paketleme
├── README.md
├── SPEC.md                 # Dil şartnamesi
├── INSTALL.md              # Kurulum ve paketleme rehberi
├── DESIGN.md               # İlk tasarım notları
├── PLAN.md                 # v0.2.0 geliştirme planı
├── CHANGELOG.md            # Sürüm geçmişi
├── LICENSE
└── .gitignore
```

### Kapsam Yönetimi

```zdl
let x = 5              # global env

fn f():
    let x = 10         # f env (parent=global)
    if true:
        let x = 15     # if env (parent=f env)
        print(x)       # → 15
    print(x)           # → 10

f()
print(x)               # → 5
```

Her `Environment` bir `parent`'a sahiptir. `get` zincirleme arar,
`set` mutable olanı bulana kadar yukarı çıkar.

---

## Python'dan Farklar

### Sözdizimi

| Python | ZDL |
|--------|-----|
| `def foo():` | `fn foo():` |
| `lambda x: x * 2` | `fn(x): x * 2` |
| `f"Hello {name}"` | `"Hello {name}"` |
| `True` / `False` | `true` / `false` |
| `None` | `none` |
| `raise ValueError("x")` | `throw ValueError("x")` |
| `except ValueError as e:` | `catch ValueError as e:` |
| `x = 5` (mutable) | `let x = 5` (immutable) |
| — | `var x = 5` (mutable) |
| `range(5)` | `0..5` |
| `import math` | `import math` (isteğe bağlı; `math` hazır gelir) |

### Davranış

| Konu | Python | ZDL |
|------|--------|-----|
| Yeniden tanımlama | Sessizce üzerine yazar | `RuntimeError: already defined` |
| Immutable | Yok | `let` |
| String interp | `f"..."` gerek | Prefix yok |
| Modül | `import` | Builtin (math, random, time, os, sys, json) + `.zd` modülleri |
| Pipe | Yok | `\|>` |
| Range | `range()` fonksiyonu | `..` / `..=` operatörü |
| Hata sınıfı | `Exception` tabanlı | `ZdlThrowable` |
| Tanımsız isim, yanlış argüman sayısı | Yakalanabilir | Yakalanmaz, program durur |
| Varsayılan argüman | Bir kez hesaplanır | Her çağrıda hesaplanır |
| `isinstance(True, int)` | `True` | `false` |

---

## SSS

### ZDL production'da kullanılabilir mi?

**Hayır.** Bu bir **eğitim dili** — geniş ekosistem veya üretim güvenliği hedeflenmedi.
0.5.0'dan beri Python bytecode'una derlendiği için normal Python'a yakın hızda
çalışır (PyPy'li hızlı paket hız testlerinde Python'u geçer); yine de üretim
yerine doğrudan Python tercih edilmelidir. ZeroDay Club'da ders için tasarlandı.

### Python yerine neden ZDL kullanayım?

Kullanma. ZDL Python'un yerine değil, **Python öğrenmenin yanında**
anlamlı. Lexer/parser/evaluator yazmayı öğrenmek için ideal bir
başlangıç.

### `let` ile `var` farkı ne?

- `let`: **immutable** — değer değiştirilemez.
- `var`: **mutable** — değer değiştirilebilir.

```zdl
let lst = [1, 2, 3]
lst.append(4)          # OK — referans aynı, içerik değişti
# lst = [4, 5, 6]      # ERROR — referansı değiştiremezsin
```

### `import` nasıl çalışır?

v0.2.0'dan itibaren `import utils`, `import utils as u`,
`from utils import topla as add` ve `import pack.utils` desteklenir.
Modüller çalıştırılan dosyanın dizininde veya geçerli dizinde `.zd`
dosyası ya da `__init__.zd` paketi olarak aranır; önbelleğe alınır ve
döngüsel import engellenir. `math`, `random`, `time`, `os`, `sys`, `json`
ise builtin olarak hazırdır.

### Kalıtım var mı?

**Evet.** `class B(A):`, `super()` ve v0.3.0'dan beri çoklu kalıtım
(`class D(B, C):`) desteklenir.

### Bazı hatalar neden yakalanmıyor?

**Bilinçli tasarım.** Tanımsız isim, sabite atama ve yanlış argüman sayısı **programlama
hatalarıdır**; `catch:` bunları gizleseydi bulmak zorlaşırdı. `int("x")` veya olmayan dosya gibi
veri hataları v0.4.0'dan beri yakalanır.

### Performans nasıl?

Kurulum programındaki ZDL, PyPy sayesinde hız testlerinin hepsinde Python 3.14'ten hızlıdır.
Linux'ta ölçülen süreler, program açılışı dahil:

| Test | ZDL | Python | Fark |
|------|-----|--------|------|
| Sınıf ve nesneler | 0,08 sn | 0,66 sn | 8 kat |
| Sayı döngüsü | 0,09 sn | 0,64 sn | 7 kat |
| Özyineleme (`fib(32)`) | 0,09 sn | 0,30 sn | 3 kat |
| Matris çarpımı | 0,09 sn | 0,28 sn | 3 kat |
| Metin ve sözlük | 0,22 sn | 0,64 sn | 3 kat |
| Asal sayı eleği | 0,20 sn | 0,37 sn | 1,8 kat |

Kendi bilgisayarında ölçmek için: `python benchmarks/run.py --zdl "$(command -v zdl)"`. Saniyenin
onda birinden kısa süren programlarda Python daha çabuk açılır. Küçük `zdl.exe` ve kaynak
koddan çalıştırma, Python ile aynı hıza yakındır.

### Windows'ta çalışır mı?

Evet. Kurulum programı ve testler her sürümde Windows'ta çalıştırılır; macOS paketi de
otomatik derlenip denenir.

### Katkı yapabilir miyim?

Evet! Bkz. [Katkı](#katkı).

---

## Roadmap

### v0.1.0 (tamamlandı)

- ✅ Lexer, parser, evaluator
- ✅ `let` / `var` mutability
- ✅ Kontrol akışı
- ✅ `fn`, lambda, closure, recursion
- ✅ Higher-order functions
- ✅ Pipe operatörü
- ✅ Range
- ✅ String interpolation
- ✅ `list`, `dict`, `tuple`
- ✅ Comprehension, slicing
- ✅ Augmented assignment
- ✅ Membership (`in`)
- ✅ `del`
- ✅ Zincirli karşılaştırma
- ✅ Pattern matching (`match`/`case`)
- ✅ `class` / `self` / `__init__` / `__str__`
- ✅ `try` / `catch` / `finally` / `throw`
- ✅ Stdlib: `math`, `random`, `time`
- ✅ REPL, CLI
- ✅ `pyproject.toml`, `pip install -e .`

### v0.2.0

- ✅ `import` / modül sistemi (`from`, `as`, paket, önbellek, döngü koruması)
- ✅ Kalıtım (`class B(A):`) ve `super()`
- ✅ Class-level değişkenler, `static fn`, `class fn`, `pub fn`
- ✅ Property getter/setter
- ✅ Dict comprehension ve nested comprehension
- ✅ Slice assignment
- ✅ Multiple assignment (`a, b = 1, 2`, destructuring)
- ✅ `assert` statement
- ✅ `os`, `sys`, `json` modülleri
- ✅ Dosya I/O (`open`)
- ✅ Daha iyi hata mesajları (kaynak satırı, işaretçi, yakın isim önerisi)

### v0.6.0 (mevcut)

- ✅ 45 dahili kütüphane (`import regex`, `dates`, `containers`, `paths`, `csv`, `decimals`, `hashing`, `commands`, `web`, `gui` ...)
- ✅ `r"..."` ham metin, noktadan sonra anahtar kelime, `__format__` desteği
- ✅ `import gui` tkinter köprüsü (CPython / tek dosya paketi; `zdui` dış paketiyle pencere ve çizim)
- ✅ `.zdlib` bütünlüğü: `SHA256SUMS` + `.zdlib.sha256` doğrulaması
- ✅ Python bytecode derleyicisi ve PyPy'li hızlı paket: hız testlerinde Python'dan hızlı

### v0.5.0

- ✅ Python bytecode derleyicisi ve PyPy'li hızlı paket

### v0.4.0

- ✅ `input()`, veri hatalarını yakalama, kendi hata sınıfların
- ✅ Varsayılan ve isimli argümanlar, `**kwargs`, sınıflarda işleçler
- ✅ `"{x:.2f}"`, `"""`, `0xFF`, bit işlemleri, `is`, tek satırlık bloklar

### v0.3.0

- ✅ `with`, `*args`, dekoratörler, çoklu kalıtım
- ✅ `zdl run` / `check` / `test` / `fmt` ve `.zdlib` paket yöneticisi
- ✅ Dil sunucusu (`zdl lsp`) ve VS Code uzantısı
- ✅ Python gerektirmeyen tek dosyalık paket

### Gelecek sürümler (plan)

- ⬜ `async` / `await`
- ⬜ Generators (`yield`)
- ⬜ Type hints
- ⬜ ZDL için yerleşik test framework'ü (`tests/` altında Python `unittest` regresyon paketi mevcut)

### Uzun Vadeli

- ⬜ JIT (Rust/C ile)
- ⬜ Web playground

---

## Katkı

ZDL **eğitim amaçlı** bir proje. Katkılar memnuniyetle karşılanır.

### Katkı Türleri

- 🐛 **Hata bildirimi** — issue aç, minimal örnek ekle
- 📝 **Dokümantasyon** — README, örnek programlar, SSS
- ✨ **Yeni özellik** — önce issue'da tartış
- 🧪 **Test** — `examples/` altına test dosyası ekle
- 🎓 **Ders materyali** — ZeroDay Club için

### Geliştirme

```bash
git clone <repo> zdl-lang
cd zdl-lang
pip install -e .

# Değişiklik sonrası tüm testler (örnekler + birim testleri + README blokları)
python -m unittest discover -s tests -v

# Tek bir örnek
python main.py examples/phase6.zd

# Yeni özellik
# 1. AST node ekle (ast_nodes.py)
# 2. Parser ekle (parser.py)
# 3. Derleyiciye ekle (compiler.py), isim tanımlıyorsa denetleyiciye de (checker.py)
# 4. Test dosyası ekle (examples/)
```

### Kod Stili

- Python PEP 8
- Değişken/fonksiyon isimleri İngilizce
- Hata mesajları kullanıcı dostu
- Her özellik için örnek `.zd` dosyası

### PR Kontrol Listesi

- [ ] Yeni özellik `examples/` altında test edildi mi?
- [ ] README güncellendi mi?
- [ ] Mevcut testler bozulmadı mı?
- [ ] Hata mesajı anlamlı mı?

---

## Lisans

MIT Lisansı — detaylar için `LICENSE` dosyasına bakın.

---

## Teşekkür

- **ZeroDay Club** — vizyon ve destek
- **Python** — ilham kaynağı
- **Rust** — `let`/`var` ayrımı için ilham
- **Elixir** — pipe operatörü için ilham

---

<div align="center">

**ZDL v0.6.0** — ZeroDay Language

_"Python kadar okunaklı, biraz daha dürüst, biraz daha güçlü."_

</div>
