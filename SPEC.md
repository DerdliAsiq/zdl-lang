# ZDL Dil Şartnamesi (SPEC.md)

**Sürüm:** 0.6.0 · **Tarih:** 2026-12-26 · **Referans uygulama:** `zdl/` (Python 3.10+)

Bu belge ZDL'nin sözdizimini ve çalışma zamanı davranışını yazarak
tanımlar. Referans: `README.md` (kullanım rehberi), `PLAN.md` (geliştirme
planı), `CHANGELOG.md` (sürüm geçmişi), `tests/` (doğrulama).

---

## 1. Amaç ve İlkeler

1. **Açıklık:** Değişkenin değişip değişmeyeceği kodda görünür (`let` / `var`).
2. **Dikgenlik:** Az kavram, çok kombinasyon (pipe, range, match bağımsızdır).
3. **Kademeli karmaşıklık:** Basit işler kısa, karmaşık işler mümkün.

ZDL eğitim amaçlı bir dildir; program çalıştırılmadan önce Python bytecode'una derlenir. Python'dan esinlenir
ama sözdizimi ve bazı davranışları bilinçli olarak farklıdır.

---

## 2. Sözcük Bilgisi (Lexical)

- **Girinti:** Python gibi anlamlıdır. INDENT / DEDENT token'ları üretilir.
  Girinti için **yalnızca boşluk** kullanılır; tab yasaktır
  (`ZdlSyntaxError`). Standart genişlik 4 boşluktur (`zdl fmt`).
- **Yorum:** `#` satır sonuna kadar.
- **Deyim sonu:** Her deyim satır sonuyla biter; bir satırda tek deyim olur.
- **Satır devamı:** Parantez içi çok satırlı ifadeler; satır `|>` ile
  bitiyorsa veya sonraki kod satırı `|>` ile başlıyorsa pipe zinciri devam eder.
- **Sayılar:** `42`, `1_000`, `0xFF`, `0b101`, `0o17` (int); `3.14`, `1e5` (float); `3..5` float
  değil, `INT DOTDOT INT`.
- **String'ler:** `"..."`, `'...'` veya çok satırlı `"""..."""` / `'''...'''`; kaçışlar `\n`, `\t`, `\\`, `\"`, `\'`.
  `"{ifade:biçim}"` Python biçim kurallarını kullanır (`.2f`, `>8`, `,`).
  Interpolation prefix'sizdir: `"Merhaba {isim}"`, `{{` → literal `{`,
  `}}` → literal `}`. İç içe tırnaklar ve süslü parantezler desteklenir.
- **Ham metin:** `r"..."`, `r'...'`, `r"""..."""`; kaçış ve interpolation yoktur (`r"\d{2}"`).
- Noktadan sonra anahtar kelime de isimdir: `regex.match(...)`.
- **Tanımlayıcı:** `[A-Za-z_][A-Za-z0-9_]*`.

### Ayrılmış Anahtar Kelimeler

```
let var fn if elif else while for in match case return break continue
import from as class pub static property del true false none and or not
try catch finally throw async await assert with pass is
```

`async` ve `await` ayrılmıştır ancak henüz uygulanmamıştır (v0.5).
`pub` parser'da kabul edilir, semantik etkisi yoktur.

---

## 3. Tipler ve Değerler

| Tip | Yazım | Not |
|-----|-------|-----|
| `int` | `42` | Python int |
| `float` | `3.14` | Python float |
| `bool` | `true` / `false` | Küçük harf |
| `none` | `none` | Python `None` |
| `str` | `"abc"` | Unicode |
| `list` | `[1, 2]` | Mutable |
| `tuple` | `(1, 2)`, `(42,)`, `()` | Immutable |
| `dict` | `{"a": 1}` | Mutable |
| `range` | `0..5`, `0..=5`, `range(...)` | Tembel; `step=0` yasak |
| `function` | `fn`, lambda | Closure tutar |
| `class` / `instance` | `class C:`, `C()` | Tekli kalıtım |
| `module` | `import`, `math` | Öznitelik erişimi |
| `file` | `open(...)` | `.read`, `.write`, `.close` |
| `set` | `set([1, 2])` | Mutable, tekrarsız |
| `error` | `ValueError("x")` | `Error`'dan türeyen sınıfın nesnesi |

`_truthy(v)` = `bool(v)`; `none`, `false`, `0`, `""`, `[]`, `{}` false.

---

## 4. Operatörler ve Öncelik

En yüksekten en düşüğe:

1. Postfix: `f(...)`, `a[i]`, `a[i:j:k]`, `a.b`, `a.m(...)`
2. `**` (sağa bağlanır; `-2 ** 2` ≡ `-(2 ** 2)`)
3. Tekli `-`, `+`, `~`
4. `*`, `/`, `//`, `%`
5. `+`, `-`
6. `<<`, `>>`; sonra `&`, `^`, `|`
7. `|>` pipe: `x |> f(a)` ≡ `f(x, a)`; `x |> f` ≡ `f(x)`
8. `..`, `..=` range
9. Karşılaştırma (zincirli): `== != < > <= >=`, `in`, `not in`, `is`, `is not`
10. `not` (`not a == b` ≡ `not (a == b)`)
11. `and`, sonra `or` (kısa devre; operandı döner)
12. Ternary: `a if cond else b`

Pipe sağ tarafı yalnızca bir fonksiyon adı veya fonksiyon çağrısı olabilir.
Aritmetik hatalar (`1/0`, `int("x")`) `ZdlRuntimeError` olarak sarılır.

---

## 5. Değişkenler ve Kapsam

```zdl
let x = 5       # immutable: yeniden atanamaz, silinemez
var y = 10      # mutable
y = 20
```

- Aynı kapsamda yeniden tanımlama → `ZdlRuntimeError: '...' is already defined`.
- `let` bir bağlamayı değiştirmez; `let lst = [1]` sonrası `lst.append(2)`
  **geçerlidir** (referans aynı, içerik değişir).
- Kapsam zinciri: `Environment(parent=...)`. Bloklar (`if`, `while`, `for`,
  `try`, `match`, fonksiyon gövdesi) yeni kapsam açar.
- `env.get`: zincirde arar; bulunamazsa `ZdlRuntimeError` + yakın isim önerisi.
- `env.set`: mutable bağlamayı bulana kadar yukarı çıkar.
- `del x`: yalnızca mutable bağlamalar; `del lst[0]`, `del obj.attr` desteklenir.

### Çoklu Atama ve Destructuring (v0.2.0)

```zdl
let a, b = 1, 2
var p, q = 10, 20
p, q = q, p                    # sağ taraf önce değerlendirilir (swap)
let (first, second) = (10, 20)
let [f, s] = [30, 40]
let (x, (y, z)) = (1, (2, 3))
```

Öğünce uyuşmazlığı → `ZdlRuntimeError`.

---

## 6. Kontrol Akışı

- `return` yalnızca fonksiyonda, `break` / `continue` yalnızca döngüde
  geçerlidir (`ZdlSyntaxError`).
- `if / elif / else`, `while`, `for x in iterable:`, `break`, `continue`.
- `for i, item in enumerate(lst):` demet açma destekler.
- `match value:` / `case pattern [if guard]:`
  - Desenler: `_` (wildcard), isim bağlama, literal (`-1` dahil), `a..b` / `a..=b`, `Tur()`,
    `p1 | p2`, `[a, *rest]`, `(a, b)`, `{"k": p}`.
- `with expr [as ad]:` → `expr.__enter__()` sonucu `ad`'a bağlanır; blok nasıl biterse
  bitsin (hata, `return`, `break`, `continue`) `expr.__exit__(tip, mesaj)` çağrılır.
  Hata yoksa ikisi de `none`; hata bastırılamaz. `open(...)` bunu destekler ve kapanır.
- Blok tek basit deyimse aynı satıra yazılabilir: `if x: print(x)`. `pass` hiçbir şey yapmaz.
- `assert cond[, "mesaj"]` → başarısızsa yakalanabilir `AssertionError`.

---

## 7. Fonksiyonlar

```zdl
fn faktoriyel(n):
    if n <= 1:
        return 1
    return n * faktoriyel(n - 1)

let kare = fn(x): x * x       # lambda
let f = fn(a, b=1): a + b     # varsayılan argüman
```

- `fn f(a, *kalan):` fazla argümanları `kalan` listesinde, `**adli` bilinmeyen isimli
  argümanları sözlükte toplar. Sıra: `a, b=1, *kalan, **adli`.
  `f(*liste)` listeyi (veya gezilebilir başka bir değeri) argümanlara, `f(**sozluk)` sözlüğü
  isimli argümanlara açar. `f(1, b=2)`: isimli argümanlar sıralılardan sonra gelir.
- Varsayılan değer her çağrıda hesaplanır ve önceki parametreleri görebilir.
- Dekoratör: `fn` veya `class` üstündeki `@ad`, `@ad(args)`, `@obj.metot`. Yukarıdan
  aşağı değerlendirilir, aşağıdan yukarı uygulanır. Metot dekoratörü fonksiyon
  döndürmelidir; `class fn` sarmalayıcısı `cls`'yi ilk argüman olarak alır.
- Varsayılanı olmayan parametreler zorunludur; uyuşmazlık → yakalanamaz `ZdlRuntimeError`.
- Lexical closure; özyineleme ve üst düzey fonksiyonlar desteklenir.
- `map`, `filter`, `reduce` kullanıcı fonksiyonu, builtin veya bound metot kabul eder.

---

## 8. Koleksiyonlar, Comprehension ve Slicing

- Liste/dict/tuple literal; indeksleme `a[i]`, `a[-1]`; dilimleme `a[start:stop:step]`.
- **Slice assignment:** `lst[1:4] = [20, 30, 40]`, `lst[::2] = [9, 9, 9]`.
- Metotlar: `list` (append, extend, pop, insert, remove, index, count, clear, copy, sort, reverse),
  `str` (upper, lower, title, capitalize, strip, lstrip, rstrip, split, splitlines, join, replace,
  startswith, endswith, find, contains, format, count, isdigit, isalpha), `dict` (keys, values,
  items, get, pop, setdefault, update, clear, copy), `set` (add, remove, discard, union,
  intersection, difference, issubset, clear, copy), `tuple` (count, index).
- **List comprehension:** `[expr for x in iter for y in iter2 if cond]`
  (demet açma: `for k, v in pairs`).
- **Dict comprehension:** `{k: v for k, v in pairs if cond}`.
- Nested comprehension: `[[x * y for y in 0..3] for x in 0..3]`.

---

## 9. Sınıflar ve Nesneler

```zdl
class Hayvan:
    let tur = "hayvan"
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
```

- Kalıtım: `class B(A):`, `class D(B, C):`. Tutarlı sıra yoksa `ZdlRuntimeError`.
- MRO: C3 sıralaması; metot/alan/property araması MRO boyunca yapılır.
- `super()` yalnızca metot içinde geçerlidir; tanımlayan sınıftan sonraki
  sınıflarda metot arar.
- Sınıf gövdesi: `fn`, `static fn` (`self` yok), `class fn` (`cls` örtük
  veya ilk parametre), `pub fn`, `property`, `let` / `var` (sınıf alanları).
- **Property:**

```zdl
property alan:
    get:
        return self.g * self.y
    set(deger):
        self.y = deger / self.g
```

- İşleç metotları: `__add__`, `__sub__`, `__mul__`, `__truediv__`, `__floordiv__`, `__mod__`,
  `__pow__`, `__and__`, `__or__`, `__xor__`, `__lshift__`, `__rshift__` (ve `__radd__` gibi sağ
  biçimleri), `__neg__`, `__eq__`, `__lt__`, `__le__`, `__gt__`, `__ge__`, `__len__`, `__bool__`,
  `__iter__`, `__contains__`, `__getitem__`, `__setitem__`, `__delitem__`, `__call__`, `__hash__`.
  `__eq__` tanımlayan sınıf `__hash__` tanımlamadan sözlük anahtarı olamaz.
- `a.f(1)`: `f` metot değilse nitelikte saklanan fonksiyon çağrılır.
- `__str__(self)` → `_to_string` tarafından kullanılır.
- `del obj.attr` yalnızca instance attrs için.

---

## 10. Hata Yönetimi

| Tür | Kaynak | Yakalanır? |
|-----|--------|------------|
| `ZdlSyntaxError` | Lexer / Parser / `check` | Hayır |
| `ZdlRuntimeError`, programlama hatası | Tanımsız isim, sabite atama, argüman sayısı, özyineleme sınırı | Hayır |
| `ZdlRuntimeError`, veri hatası | `int("x")`, `1 / 0`, `liste[99]`, dosya hataları | Evet |
| `ZdlThrowable` | `throw`, `assert` | Evet |

```zdl
try:
    throw ValueError("kötü değer")
catch ValueError as e:
    print(e)          # mesaj (string)
finally:
    print("temizlik")
```

- Birden çok `catch` olabilir; ilk uyan çalışır. Üst sınıf alt sınıfı da yakalar. Türsüz
  `catch:` sonda olur ve yakalanabilen her hatayı yakalar.
- `as e`: yerleşik hata sınıflarında **mesaj metni**, kullanıcının sınıfında **nesne**
  (`e.message` ve kendi nitelikleri).
- Hata sınıfı `Error`'dan veya onun bir alt sınıfından türer: `class Hatam(ValueError):`.
- Hata çıktısı: `dosya: satır:sütun: ...`, kaynak satırı, `^` işaretçisi ve
  mümkünse `Hint: did you mean '...'?` / tip önerisi.

---

## 11. Modüller ve Kitabxanalar

```zdl
import utils
import utils as u
from utils import topla, PI as pi
import pack.utils          # pack/utils.zd; pack.utils.ad ile erişilir
import pack                # pack/__init__.zd
```

**Arama sırası (`ModuleLoader`):**
1. Çalıştırılan dosyanın dizini
2. Geçerli çalışma dizini (cwd)
3. Proje kökündeki `.zdl/lib/<paket>/src/` (kök, cwd'den yukarı doğru aranır)
4. PyInstaller tek dosya paketinde `sys._MEIPASS` (frozen)

`import pack.utils`, varsa önce `pack/__init__.zd` dosyasını çalıştırır.
Modüller önbelleğe alınır; döngüsel import `ZdlRuntimeError` üretir.
Kurulum sırasında kitabxana kodu **asla otomatik çalıştırılmaz**.
`zdl.toml` içindeki `zdl = ">=X.Y.Z"` koşulu kurulumda denetlenir.
Paket adı yalnızca harf, rakam, `-` ve `_` içerir (`-` ile başlayamaz).
`zdl pack` adı `.` ile başlayan dosya ve klasörleri pakete koymaz.

Yerleşik modüller: `math` (alt modülleri `math.stats`, `math.matrix`, `math.calculus`),
`random`, `time`, `os`, `sys`, `json`. Hazır gelirler; `import math`, `import math as m` ve
`from math import sqrt` da geçerlidir. Arama yollarında aynı adlı `.zd` dosyası varsa o alınır;
yerleşik fonksiyonlar (ayrı kapsamdadır, aynı ad yeniden tanımlanabilir): `input`, `type`,
`isinstance`, `list`, `tuple`, `dict`, `set`, `abs`, `round`, `min`, `max`, `ord`, `chr`, `print`, `len`, `str`, `int`, `float`, `bool`,
`range`, `sum`, `sorted`, `reversed`, `enumerate`, `zip`, `any`, `all`,
`map`, `filter`, `reduce`, `open`.

Öteki yerleşik kütüphaneler (`regex`, `dates`, `containers`, `paths`, `web` ...) `import`
ister ve ilk kullanımda yüklenir; tam liste README'nin "İçe Aktarılan Kütüphaneler"
bölümündedir. Nesneleri sınıftır (`isinstance(x, dates.Date)`); hataları `catch` ile yakalanır.

---

## 12. Komut Satırı Arayüzü

| Komut | Açıklama |
|-------|----------|
| `zdl` | REPL (`.help`, `.vars`, `.reset`, `.clear`, `.quit`) |
| `zdl run file.zd [args...]` / `zdl file.zd [args...]` | Çalıştır |
| `zdl check file.zd...` | Çalıştırmadan sözdizimi + tanımsız isim kontrolü |
| `zdl test [path]` | `tests/` altındaki unittest + `.zd` testlerini çalıştır |
| `zdl fmt file.zd [--check]` | 4 boşluk girinti, trailing whitespace ve boş satır normalizasyonu |
| `zdl lsp` | Dil sunucusu: stdio üzerinden JSON-RPC (tanılama, tamamlama, tanım, bilgi, biçimlendirme) |
| `zdl pack <dir>` | `.zdlib` ZIP paketi oluştur |
| `zdl add github:user/repo@1.2.0` | Sabit sürümden paket ekle |
| `zdl install` / `remove` / `list` / `publish` | Bağımlılık yönetimi |
| `zdl --version` / `--help` | Sürüm / yardım |

Çıkış kodları: `0` başarı, `1` hata.

---

## 13. v0.5 ve Sonrası (Kapsam Dışı)

`async` / `await`, `yield`, type hints ve `zdl check --strict`, `import *`, `os.environ` tam mutasyonu, bytecode compiler.
