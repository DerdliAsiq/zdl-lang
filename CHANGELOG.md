# Changelog

ZDL'nin sürüm geçmişi. Format: [Keep a Changelog](https://keepachangelog.com/tr/1.1.0/).

## [Unreleased]

### Added
- `import gui` köprüsü (`tkinter`): pencere, tuval çizimi ve widget'lar; CPython ve tek dosya paketinde çalışır
- `.zdlib` bütünlüğü: `zdl pack` arşive `SHA256SUMS` ve yanında `.zdlib.sha256` yazar; kurulum/indirme bunları doğrular

## [0.6.0] — 2026-12-26

### Added
- `import` ile alınan 44 yerleşik kütüphane: `regex`, `dates`, `containers`, `sequences`, `paths`,
  `csv`, `decimals`, `hashing`, `commands`, `web` ... (tam liste README'de)
- `r"..."` ham metin: `r"\d{2}"`; noktadan sonra anahtar kelime (`regex.match`)
- `os`: `makedirs`, `chdir`, `walk`, `getenv`, `cpu_count`, `getpid`, `name`, `sep`; `os.path`:
  `abspath`, `splitext`, `getsize`, `getmtime`, `expanduser`; `sys`: `read_input`, `print_error`
- `"{x:.2f}"`, sınıfın `__format__` metodunu kullanır

## [0.5.0] — 2026-12-25

### Added
- Hızlı paket: ZDL, PyPy ile birlikte gelir. Windows kurulum programı artık budur; Linux ve
  macOS için `zdl-fast-*.tar.gz`. Hız testlerinin hepsinde Python'dan hızlıdır (`benchmarks/`)

### Changed
- ZDL artık programı Python bytecode'una derler; döngü ve fonksiyon ağırlıklı programlar 0.4.0'a
  göre 100 kat kadar hızlıdır, normal Python ile çalışınca Python'a yakın hızdadır
- Açılış süresi 0,12 saniyeden 0,04 saniyeye indi
- Özyineleme sınırı yaklaşık 240'tan binlere çıktı
- Bazı hata mesajları değişti: `'int' is not iterable` (önceden `'5' is not iterable`); konum
  çoğunlukla deyimin başı yerine hatalı ifadeyi gösterir

### Fixed
- `import m` aynı kapsamda ikinci kez yazılırsa hata vermez

## [0.4.0] — 2026-12-25

### Added
- `input()`, `type()`, `isinstance()`, `list`, `tuple`, `dict`, `set`, `ord`, `chr`, `abs`, `round`, `min`, `max`
- Birden çok `catch`, `catch as e`, kendi hata sınıfların (`class Hatam(ValueError):`), `Error`,
  `OSError`, `FileNotFoundError`, `EOFError`, `OverflowError`
- Varsayılan ve isimli argümanlar, `**kwargs`; `print(sep=, end=)`, `sorted(key=, reverse=)`
- Sınıflarda işleçler: `__add__`, `__eq__`, `__lt__`, `__len__`, `__iter__`, `__getitem__`, `__call__` ...
- `"{x:.2f}"` biçimleri, `"""` çok satırlı metin, `0xFF`, `0b1`, `1_000`, `1e5`
- Bit işlemleri (`& | ^ ~ << >>`), `is` / `is not`, `pass`, tek satırlık bloklar (`if x: print(x)`)
- `case -1:`, `case Sinif():`; `for satir in dosya:`; yeni liste, metin, sözlük ve küme metotları

### Changed
- `catch`, `int("x")` ve `1 / 0` gibi veri hatalarını da yakalar; tanımsız isim gibi programlama
  hatalarını yakalamaz
- `pass` ve `is` ayrılmış anahtar kelimedir
- `print([true, none])` çıktısı `[true, none]` (önceden `[True, None]`); `", ".join` da böyle
- Yerleşik metotlara verilen fazla argüman hata verir (`[3, 1].sort(true)`)

### Fixed
- Yerleşik isimler yeniden kullanılabilir: `let sum = 5`, `from time import time`
- `self.f` içinde saklanan fonksiyon `a.f(1)` ile çağrılabilir
- Yakalanmayan `throw` hatası satır numarasını gösterir
- Ctrl+C, Python hata dökümü göstermeden programı durdurur

## [0.3.2] — 2026-12-25

### Added
- `math`, Python'un `math` modülündeki bütün isimleri içerir (41 yeni: `asin`, `factorial`,
  `comb`, `hypot`, `isclose`, `gamma` ...)
- `math` ekleri: `min`, `max`, `clamp`, `sign`, `lerp`, `remap`, `is_prime`, `primes`,
  `next_prime`, `factorize`, `divisors`, `fib`, `digits`, `phi`
- `math.stats`, `math.matrix` ve `math.calculus` alt modülleri
- Yerleşik modüller `import` ile de alınabilir: `import math`, `from math import sqrt`

### Changed
- Kaynak koddan çalıştırmak için en düşük sürüm Python 3.10 (hazır paketler etkilenmez)

### Fixed
- `os` fonksiyonları değişkene atanabilir ve `map` gibi fonksiyonlara verilebilir

## [0.3.1] — 2026-12-25

### Added
- Windows kurulum programı (`zdl-setup-windows-x64.exe`): `zdl` komutunu PATH'e ekler,
  yönetici izni istemez, Ayarlar → Uygulamalar'dan kaldırılabilir

## [0.3.0] — 2026-12-25

### Added
- `with expr as ad:` ve `__enter__` / `__exit__`; `open()` dosyaları destekler
- `*args`: tanımda `fn f(a, *kalan)`, çağrıda `f(*liste)`
- Dekoratörler: `fn`, `class` ve metotlarda `@ad`, `@ad(args)`, `@obj.metot`
- Çoklu kalıtım (`class D(B, C):`), C3 sıralaması ve iş birlikçi `super()`
- `zdl lsp`: hata gösterimi, tamamlama, tanıma gitme, üzerine gelince bilgi, biçimlendirme;
  VS Code uzantısı bunu kullanır
- `SPEC.md` — yazılı ZDL dil şartnamesi (sözcük bilgisi, tipler, öncelik,
  kapsam, OOP, hata ve modül kuralları, CLI)
- CLI alt komutları: `zdl run`, `zdl check`, `zdl test`, `zdl fmt`
- `zdl check` ile çalıştırmadan sözdizimi ve tanımsız isim + öneri kontrolü
- `zdl fmt` ile 4 boşluk girinti / boş satır / trailing whitespace normalizasyonu
- `.zdlib` kitabxana sistemi: `zdl pack`, `zdl add github:user/repo@1.2.0`,
  `zdl install`, `zdl remove`, `zdl list`, `zdl publish`, `zdl.toml` ve
  `zdl.lock` (SHA256), güvenli ZIP çıkarma ve `import` entegrasyonu
- PyInstaller tek dosya paketleme (`zdl.spec`, `scripts/build.py`,
  `INSTALL.md`, `.[build]` extra)
- VS Code uzantısı (`vscode-extension/`): renklendirme, girinti, kod kalıpları,
  `ZDL: Dosyayı Çalıştır` komutu ve `zdl.executable` ayarı

### Changed
- `with` ayrılmış anahtar kelimedir; bu adı taşıyan değişkenler yeniden adlandırılmalıdır
- `zdl check` kapsamları tanır: bloğun dışında kullanılan yerel isimleri ve tanımsız
  değişkene atamayı bildirir
- Her deyim ayrı satırda olmalıdır; `let x = 1 let y = 2` artık sözdizimi hatasıdır
- Fonksiyon dışında `return`, döngü dışında `break` / `continue` sözdizimi hatasıdır
- `import pack.utils` artık `pack` adına paketi bağlar: `pack.utils.ad`
  (önceden `pack.ad`); varsa `pack/__init__.zd` da çalıştırılır
- `zdl check` birden çok dosya alır
- Lexer hataları İngilizcedir; satır ve sütun taşır

### Fixed
- `import m` sonrası `m.Sinif()` çağrılabilir
- `super()`, lambda ve iç fonksiyonlarda doğru sınıfı bulur
- Windows'ta dosyaya yönlendirilen çıktı Türkçe karakterlerde çökmez (UTF-8)
- Ham Python hataları (`-"a"`, `{[1]: 2}`, `[1,2][::0]`, sonsuz özyineleme) kullanıcıya sızmaz
- Modül içindeki hatalar modülün dosya adını ve satırını gösterir
- `"{isim}"` içindeki hatalar gerçek satır ve sütunu gösterir; `"{a b}"` hata verir
- Konumsuz hatalar (`already defined` gibi) deyimin satırını gösterir
- Miras alınan property, tanımlandığı modülün isimlerini görür
- `zdl test`, `sys.exit(0)` ile biten testi başarılı sayar
- Kurulu paketler projenin alt klasörlerinden de bulunur
- `zdl add` `1.0.0` etiketi yoksa `v1.0.0` etiketini dener
- Klasör girdisi içeren `.zdlib` arşivleri kurulabilir
- Paketin `zdl = ">=X.Y.Z"` koşulu kurulumda denetlenir
- Python 3.11 öncesinde `zdl.toml` değerlerindeki `#` korunur
- Paket adı doğrulanır: `../` içeren adlar `.zdl/lib` dışındaki klasörleri silemez
- Kurulum ve testler sabit `/tmp/opencode` klasörüne bağlı değil
- `zdl pack` gizli dosyaları (`.env` gibi) pakete koymaz
- `zdl install` sürüm yükseltirken eski sürümün SHA256 değerini kullanmaz
- `zdl add` / `zdl remove` `zdl.toml` içindeki yorumları ve listeleri korur

## [0.2.0] — 2026-12-24

### Added
- `assert koşul[, "mesaj"]` — başarısızlıkta yakalanabilir `AssertionError`
- Multiple assignment ve destructuring: `let a, b = 1, 2`, `p, q = q, p`,
  `let (x, (y, z)) = ...`, `let [f, s] = ...`
- Slice assignment: `lst[1:4] = [...]`, `lst[::2] = [...]`
- Dict comprehension ve nested / çoklu `for` comprehension
- Tekli kalıtım `class B(A):`, MRO ve `super()`
- Class-level `let`/`var` alanları, `static fn`, `class fn`, `pub fn`
- `property ad:` bloğu (`get:` / `set(par):`)
- `import`, `from ... import ... as ...`, paket (`__init__.zd`), modül önbelleği
  ve döngüsel import koruması
- `open()` dosya nesnesi (`read`, `readline`, `readlines`, `write`, `close`)
- `os`, `sys` ve `json` standart modülleri
- Geliştirilmiş hata mesajları: kaynak satırı, kolon işaretçisi, yakın isim
  önerisi (Levenshtein) ve tip hatası ipucu

### Changed
- `ZdlError` artık `line`, `col`, `source_line` ve `hint` taşır
- `Evaluator` kaynak metnini ve modül arama yollarını alır
- `ZdlRuntimeError` yakalanabilir `ZdlThrowable` ile ayrı tutulmaya devam eder

### Fixed
- Ham Python istisnaları (`ZeroDivisionError`, `ValueError`, `TypeError`)
  artık `ZdlRuntimeError` olarak sarılır
- `Range`: negatif adım + `inclusive` ve `step=0` kenar durumları
- `map` / `filter` / `reduce` builtin ve bound metotları kabul eder
- String interpolation içinde süslü parantez ve kaçışlı tırnak işleme
- Python 3.8+ uyumu (`from __future__ import annotations`)
- `README.md`, `PLAN.md` ve `DESIGN.md` üretim kalıntılarından temizlendi

### Breaking Changes
- `assert`, `static`, `property` yeni ayrılmış anahtar kelimelerdir
- `class B(A):` artık geçerlidir; çoklu kalıtım v0.3'e ertelendi

## [0.1.0] — 2026-12-24

### Added
- Lexer, parser, AST ve tree-walking evaluator
- `let` / `var` açık değişebilirlik, kontrol akışı, `fn`, lambda, closure
- Pipe (`|>`), range (`..` / `..=`), string interpolation
- `list`, `dict`, `tuple`, comprehension, slicing, pattern matching
- `class` / `self` / `__init__` / `__str__`, `try` / `catch` / `finally` / `throw`
- Stdlib: `math`, `random`, `time`; REPL ve CLI
