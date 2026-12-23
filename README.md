## 📦 Parça 1/7 — Kapak + İçindekiler + Neden + Kurulum

```bash
cat > ~/zdl-lang/README.md << 'MDEOF'
<div align="center">

# ZDL — ZeroDay Language

**Python kadar okunaklı, biraz daha dürüst, biraz daha güçlü.**

ZeroDay Club için eğitim amaçlı geliştirilmiş, Python'dan esinlenmiş programlama dili.

[![Version](https://img.shields.io/badge/version-0.1.0-blue.svg)]()
[![Python](https://img.shields.io/badge/python-3.8%2B-yellow.svg)]()
[![License](https://img.shields.io/badge/license-MIT-green.svg)]()
[![Dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen.svg)]()

</div>

---

## İçindekiler

- [Neden ZDL?](#neden-zdl)
- [Kurulum](#kurulum)
- [Hızlı Başlangıç](#hızlı-başlangıç)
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
koruyup üstüne **açıklık** ve **güç** ekler.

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
| Modül | `import math` | `math.sqrt(16)` (builtin) |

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

### Gereksinimler

- **Python 3.8+** (standart kütüphane yeterli)
- **Hiçbir dış bağımlılık yok** — sadece Python stdlib
- Platform: Linux, macOS, Windows (test edilen: CachyOS Linux)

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
MDEOF

wc -l ~/zdl-lang/README.md
```

**Beklenen:** `~140` satır.

---

## 📦 Parça 2/7 — Dil Rehberi: Değişkenler + Veri Tipleri + Operatörler

```bash
cat >> ~/zdl-lang/README.md << 'MDEOF'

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
MDEOF

wc -l ~/zdl-lang/README.md
```

**Beklenen:** `~350` satır (toplam).

---

## 📦 Parça 3/7 — String Interpolation + Kontrol Akışı + Fonksiyonlar

```bash
cat >> ~/zdl-lang/README.md << 'MDEOF'

---

### String Interpolation

ZDL'nin string interpolasyonu **prefix'siz** çalışır — `f"..."` yazmana gerek yok.

```zdl
let isim = "World"
print("Hello, {isim}!")         # → Hello, World!
print("1 + 1 = {1 + 1}")        # → 1 + 1 = 2
print("2 ** 10 = {2 ** 10}")    # → 2 ** 10 = 1024

fn kare(n): return n * n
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
MDEOF

wc -l ~/zdl-lang/README.md
```

**Beklenen:** `~600` satır.

---

## 📦 Parça 4/7 — Pipe + Koleksiyonlar + Comprehension + Slicing + Pattern Matching

```bash
cat >> ~/zdl-lang/README.md << 'MDEOF'

---

### Pipe Operatörü

`x |> f(a)` ifadesi `f(x, a)`'ya eşdeğerdir. **Pipe, soldaki değeri ilk argüman olarak enjekte eder.**

```zdl
fn topla(a, b): return a + b

print(5 |> topla(3))     # → 8  (topla(5, 3))
```

#### Zincirleme

```zdl
fn iki_kat(n): return n * 2
fn buyuk_mu(n): return n > 10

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
MDEOF

wc -l ~/zdl-lang/README.md
```

**Beklenen:** `~950` satır.

---

## 📦 Parça 5/7 — Sınıflar + Hata Yönetimi + Stdlib

```bash
cat >> ~/zdl-lang/README.md << 'MDEOF'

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

#### Sınırlamalar (v0.1)

- ❌ Kalıtım (`class B(A):`) — v0.2
- ❌ `super()` — v0.2
- ❌ Class-level değişkenler — v0.2
- ❌ `@staticmethod` / `@classmethod` — v0.2
- ❌ Property getter/setter — v0.2

---

### Hata Yönetimi

ZDL iki tür hata ayırır:

| Tür | Kaynak | Yakalanır? |
|-----|--------|------------|
| **`ZdlRuntimeError`** | Dil hataları (`1/0`, tanımsız değişken) | ❌ Program çöker |
| **`ZdlThrowable`** | Kullanıcı `throw`'ları | ✅ `catch` yakalar |

**Bu ayrım bilinçlidir** — dil hataları gerçek hatalardır, gizlenmemeli.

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

# 3. Bare catch (her şey)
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

`ValueError`, `TypeError`, `RuntimeError`, `KeyError`,
`IndexError`, `ZeroDivisionError`, `RangeError`, `AssertionError`

---

## Standart Kütüphane

ZDL'de **`import` yoktur** — tüm modüller ve builtin'ler doğrudan erişilebilir.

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

### `math` Modülü

| Sabit/Fonksiyon | Açıklama |
|-----------------|----------|
| `math.pi` | π ≈ 3.14159... |
| `math.e` | e ≈ 2.71828... |
| `math.tau` | 2π ≈ 6.28318... |
| `math.inf` | Sonsuzluk |
| `math.sqrt(x)` | Karekök |
| `math.pow(x, y)` | x^y (float) |
| `math.abs(x)` | Mutlak değer |
| `math.floor(x)` | Aşağı yuvarla |
| `math.ceil(x)` | Yukarı yuvarla |
| `math.round(x)` | En yakına yuvarla |
| `math.sin(x)` | Sinüs |
| `math.cos(x)` | Kosinüs |
| `math.tan(x)` | Tanjant |
| `math.atan2(y, x)` | Arktanjant 2 |
| `math.log(x)` | Doğal logaritma |
| `math.log2(x)` | Log₂ |
| `math.log10(x)` | Log₁₀ |
| `math.exp(x)` | e^x |
| `math.gcd(a, b)` | En büyük ortak bölen |
| `math.degrees(x)` | Radyan → derece |
| `math.radians(x)` | Derece → radyan |
| `math.isnan(x)` | NaN mı? |
| `math.isinf(x)` | Sonsuz mu? |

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
MDEOF

wc -l ~/zdl-lang/README.md
```

**Beklenen:** `~1300` satır.

---

## 📦 Parça 6/7 — REPL + Örnek Programlar + Mimari

```bash
cat >> ~/zdl-lang/README.md << 'MDEOF'

---

## REPL

```bash
zdl
```

```
ZDL 0.1.0 — ZeroDay Language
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

ZDL klasik bir **yorumlayıcı (interpreter)**dır:

```
┌─────────┐    ┌───────┐    ┌────────┐    ┌────────────┐    ┌─────────┐
│ Source  │───▶│ Lexer │───▶│ Parser │───▶│    AST     │───▶│Evaluator│
│ (.zd)   │    │       │    │        │    │ (nodes)    │    │         │
└─────────┘    └───────┘    └────────┘    └────────────┘    └─────────┘
                  │             │                                  │
                  ▼             ▼                                  ▼
              Token        SyntaxError                       Output
```

### 5 Katman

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

Soyut sözdizimi ağacı düğümleri — `dataclass` tabanlı. Her düğüm
`line`/`col` bilgisi taşır (hata mesajları için).

**4. Evaluator** (`zdl/evaluator.py`)

AST'yi **çalıştırır**. Ortam (Environment) zinciri ile kapsam yönetimi,
`Function`/`Class`/`Instance` gibi çalışma zamanı nesneleri.

**5. REPL** (`zdl/repl.py`)

Etkileşimli kabuk — aynı evaluator'ı persistent olarak kullanır.

### Dosya Yapısı

```
zdl-lang/
├── zdl/
│   ├── __init__.py         # versiyon
│   ├── tokens.py           # Token tipleri
│   ├── lexer.py            # Metin → Token
│   ├── ast_nodes.py        # AST düğümleri
│   ├── parser.py           # Token → AST
│   ├── evaluator.py        # AST → Çalıştır
│   ├── errors.py           # Hata sınıfları
│   ├── repl.py             # Etkileşimli kabuk
│   ├── cli.py              # Komut satırı arayüzü
│   └── __main__.py         # `python -m zdl` için
├── examples/               # Örnek .zd dosyaları
├── main.py                 # Geriye dönük uyumluluk
├── pyproject.toml          # Paketleme
├── README.md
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
MDEOF

wc -l ~/zdl-lang/README.md
```

**Beklenen:** `~1550` satır.

---

## 📦 Parça 7/7 — Python Farkları + SSS + Roadmap + Katkı + Lisans

```bash
cat >> ~/zdl-lang/README.md << 'MDEOF'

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
| `import math` | `math.sqrt(...)` (direkt) |

### Davranış

| Konu | Python | ZDL |
|------|--------|-----|
| Yeniden tanımlama | Sessizce üzerine yazar | `RuntimeError: already defined` |
| Immutable | Yok | `let` |
| String interp | `f"..."` gerek | Prefix yok |
| Modül | `import` | Builtin (math, random, time) |
| Pipe | Yok | `\|>` |
| Range | `range()` fonksiyonu | `..` / `..=` operatörü |
| Hata sınıfı | `Exception` tabanlı | `ZdlThrowable` |
| Dil hataları | Exception | `ZdlRuntimeError` (yakalanmaz) |

---

## SSS

### ZDL production'da kullanılabilir mi?

**Hayır.** Bu bir **eğitim dili** — hız, güvenlik, ekosistem hedeflenmedi.
Python'un 1000x yavaşı olabilir. ZeroDay Club'da ders için tasarlandı.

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

### `import` neden yok?

v0.1.0'da **bilinçli olarak** yok. Sebep: `import` sistemi (sys.path,
relative import, paket yapısı, döngüsel import) v0.1 kapsamına göre ağır.
Bunun yerine `math`, `random`, `time` builtin olarak hazır.

v0.2.0'da `import` gelecek.

### Kalıtım var mı?

v0.1.0'da **yok**. `class B(A):` sözdizimi parse edilmez. v0.2.0'da
gelecek.

### `ZdlRuntimeError` neden yakalanmıyor?

**Bilinçli tasarım.** Dil hataları (`1/0`, `undefined variable`,
`wrong arg count`) **gerçek programlama hataları** — yakalanıp
gizlenmemeli. Kullanıcı hataları `throw` ile fırlatılır ve `catch` yakalar.

### Performans nasıl?

Lexer + parser + evaluator hiyerarşik — Python'un 100-1000x yavaşı
olabilir. Yine de küçük programlar için yeterli:

```zdl
for i in 0..100000:
    toplam += i
# → ~1-2 saniye
```

### Windows'ta çalışır mı?

Teorik olarak evet (sadece Python stdlib). Test edilen platform:
CachyOS Linux x86_64. Windows/macOS'ta denenmedi.

### Katkı yapabilir miyim?

Evet! Bkz. [Katkı](#katkı).

---

## Roadmap

### v0.1.0 (mevcut)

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

### v0.2.0 (planlanan)

- ⬜ `import` / modül sistemi
- ⬜ Kalıtım (`class B(A):`)
- ⬜ `super()`
- ⬜ Class-level değişkenler
- ⬜ `@staticmethod` / `@classmethod`
- ⬜ Property getter/setter
- ⬜ Dict comprehension
- ⬜ Nested comprehension
- ⬜ Slice assignment
- ⬜ Multiple assignment (`a, b = 1, 2`)
- ⬜ `assert` statement
- ⬜ `os`, `sys`, `json` modülleri
- ⬜ Dosya I/O
- ⬜ Daha iyi hata mesajları

### v0.3.0 (fikir)

- ⬜ `async` / `await`
- ⬜ Generators (`yield`)
- ⬜ Decorators (`@foo`)
- ⬜ Type hints
- ⬜ Bytecode compilation
- ⬜ Test framework

### Uzun Vadeli

- ⬜ JIT (Rust/C ile)
- ⬜ Package manager (`zdlpkg`)
- ⬜ Dil sunucusu (LSP)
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

# Değişiklik sonrası test
python main.py examples/phase6.zd

# Yeni özellik
# 1. AST node ekle (ast_nodes.py)
# 2. Parser ekle (parser.py)
# 3. Evaluator ekle (evaluator.py)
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

**ZDL v0.1.0** — ZeroDay Language

_"Python kadar okunaklı, biraz daha dürüst, biraz daha güçlü."_

</div>
MDEOF

wc -l ~/zdl-lang/README.md
ls -lh ~/zdl-lang/README.md
```

**Beklenen:** `~1900-2000` satır, `~40-50 KB`.

---

## 🚀 Doğrulama

```bash
cd ~/zdl-lang
echo "=== Satır sayısı ==="
wc -l README.md
echo "=== Karakter ==="
wc -m README.md
echo "=== Boyut ==="
ls -lh README.md
echo "=== İlk 10 satır ==="
head -10 README.md
echo "=== Son 10 satır ==="
tail -10 README.md
```

**Beklenen:** ~1900 satır, ~45 KB, başında kapak, sonunda teşekkür.

---

## 📊 Her Parça Sonrası Kontrol

| Parça | Sonrası Satır | Kontrol |
|-------|---------------|---------|
| 1 | ~140 | `wc -l` |
| 2 | ~350 | `grep -c "###" README.md` → ~8 |
| 3 | ~600 | `grep -c "```zdl" README.md` → ~30 |
| 4 | ~950 | `grep -c "```zdl" README.md` → ~60 |
| 5 | ~1300 | `grep -c "class " README.md` → ~10 |
| 6 | ~1550 | `grep -c "###" README.md` → ~40 |
| 7 | ~1900 | `tail -5 README.md` → kapak |

---

## 🎯 Neden Bu Sefer Çalışacak?

1. **Parçalar küçük** — her biri ~150 satır, heredoc buffer'ı taşmaz
2. **Bash'tesin** — fish'in `<<` sorunu yok
3. **Append (`>>`)** — bir parça takılsa bile diğerleri etkilenmez
4. **Her parça sonrası `wc -l`** — nerede olduğunu görürsün

---

Her parçayı sırayla yapıştır, aralarda `wc -l` çıktısını bana yaz. **Beklenen satır sayısı tutmazsa** hangi parçada takıldığını söyle, o parçayı daha da küçük dilimleyeyim.

Sonra `exit` ile fish'e dön, `git add README.md && git commit -m "docs: comprehensive README"` ile tamamla. 🚀