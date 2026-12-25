# ZDL 0.4.0 — Günlük Kullanım Sürümü Planı

**Tarih:** 2026-12-25 · **Durum:** onay bekliyor, kod yazılmadı · 0.3.0 planı aşağıda duruyor.

**Hedef:** Kullanıcıdan bilgi alan, hatayı karşılayan, küçük ama gerçek programlar yazılabilsin.

## Kararlar (öneri)

1. **`catch` veri hatalarını yakalar, programlama hatalarını yakalamaz.**
   Yakalanır: `int("x")`, `1 / 0`, `liste[99]`, olmayan dosya. Yakalanmaz: tanımsız isim,
   sabite atama, yanlış argüman sayısı, sonsuz özyineleme.
2. **`catch ... as e`:** yerleşik hatalarda `e` şimdiki gibi mesaj metnidir. Kendi hata
   sınıfında `e` nesnenin kendisidir (`e.message` ve kendi alanları).
3. **Varsayılan değer her çağrıda yeniden hesaplanır.** Python'daki `fn f(a=[])` tuzağı olmaz.
4. **Yerleşik isimler üst kapsama taşınır.** Şimdi `let sum = 5` hata veriyor. Bu değişmeden
   `list`, `type`, `max` gibi isimler eklenirse, bu adları kullanan programlar bozulur.

## Aşama 1 — Temel

- [ ] Yerleşik isimler üst kapsamda; kullanıcı aynı adı tanımlayabilir
- [ ] `catch` veri hatalarını yakalar; hata türleri: `ValueError`, `TypeError`, `KeyError`,
      `IndexError`, `ZeroDivisionError`, `FileNotFoundError`, `OSError`, `EOFError`
- [ ] Birden çok `catch`; kendi hata sınıfı (`class Hatam(ValueError):`), üst tür alttakini yakalar
- [ ] `input(soru)`; girdi biterse yakalanabilir `EOFError`
- [ ] `type(x)`, `isinstance(x, Tur)`, `list`, `dict`, `set`, `tuple`, `ord`, `chr`,
      `min`, `max`, `abs`, `round`
- [ ] `pass`

**Bitti sayılır:** Yanlış girişte yeniden soran sayı tahmin oyunu örnek olarak çalışır.

## Aşama 2 — Fonksiyonlar ve sınıflar

- [ ] Varsayılan argüman (`fn f(a, b=1)`), isimli argüman (`f(1, b=2)`), `**kwargs`
      (dekoratörler isimli argümanları ancak bununla iletebilir)
- [ ] `print(..., sep=, end=)`, `sorted(liste, key=, reverse=)`, `liste.sort(key=, reverse=)`,
      `math.isclose(a, b, rel_tol=)`
- [ ] Özel metotlar: `__add__` ve diğer işlemler, `__eq__`, `__lt__`, `__len__`, `__getitem__`,
      `__setitem__`, `__contains__`, `__iter__`, `__call__`, `__bool__`
- [ ] `self.f` içindeki fonksiyon `a.f(1)` ile çağrılabilir

**Bitti sayılır:** `Vektor` sınıfı `+`, `==`, `len()`, `for` ve `sorted` ile çalışır.

## Aşama 3 — Yazım kolaylıkları

- [ ] `"{x:.2f}"` biçimleri ve çok satırlı metin (`"""`)
- [ ] `0xFF`, `0b101`, `1_000`, `1e5`; bit işlemleri `& | ^ ~ << >>`
- [ ] `is` / `is not`, `case -1:`, `case Sinif():`, tek satırlık `if x: ...`
- [ ] Liste: `extend`, `count`; metin: `title`, `capitalize`, `lstrip`, `rstrip`, `splitlines`;
      sözlük: `setdefault`; dosya: `for satir in dosya`
- [ ] `print([true, none])` çıktısı `[true, none]`
- [ ] Metotlara verilen fazla argüman hata verir (`[3, 1].sort(true)`)

**Bitti sayılır:** Yeni yazımları kullanan örnek dosya `run`, `check` ve `fmt`'den geçer.

## Her aşamada

Testler, `examples/`, `README.md`, `SPEC.md`, `CHANGELOG.md`, `zdl check`, `zdl fmt`, `zdl lsp` ve
VS Code renklendirmesi birlikte güncellenir. Ayrı commit atılır, CI geçmeden sonrakine geçilmez.

## Eski kodu etkileyebilecekler

| Değişiklik | Etki |
|---|---|
| `pass` ve `is` ayrılmış kelime | Bu adları taşıyan değişkenler yeniden adlandırılmalı |
| `catch:` artık veri hatalarını da yakalar | Eskiden programı bitiren `1 / 0` sessizce yakalanabilir |
| `[true, none]` çıktısı | Çıktıyı metin olarak karşılaştıran kod değişir |
| Metotlarda fazla argüman | Eskiden yok sayılan yazım hata verir |

## Riskler

| Risk | Önlem |
|---|---|
| `"""` satır satır çalışan lexer'ı ve `zdl fmt`'yi etkiler | Metnin içi `fmt` sonrasında aynen kalmalı; ayrı testler |
| `|` hem desende hem bit işleminde, `|>` ayrıca var | Üçünü birlikte deneyen parser testleri |
| `__eq__` tanımlı nesne sözlük anahtarı olursa yanlış sonuç | `__hash__` yoksa açık hata |
| Kapsam değişikliği `import` ile dışa verilen isimleri bozabilir | Mevcut modül testleri değişmeden geçmeli |

## 0.5'e kalanlar

Hız ve özyineleme sınırı, `yield`, `async`, tip yazımı, düzenli ifade / tarih / HTTP modülleri.

---

# ZDL 0.3.0 — Analiz ve Uygulama Planı

**Güncelleme:** 2026-12-25 · Bugünkü kodla karşılaştırılarak düzeltildi.

## 1. Kapsam

| Aşama | İçerik | Sürüm |
|---|---|---|
| 0 | Taban: hata konumları, traceback'ler, CLI ve paket düzeltmeleri | 0.3.0 |
| 1 | VS Code uzantısı | 0.3.0 |
| 2 | `with`, `*args`, decorators, çoklu kalıtım | 0.3.0 |
| 3 | `zdl lsp` | 0.3.0 |
| 4 | Tip annotasyonları, `zdl check --strict` | 0.4 |
| 5 | Generators, `async` / `await` | 0.4 |
| — | Bytecode, ZDL'de yazılmış kompilyator | Daha sonra |

- **Çıkarıldı:** `import *`. Değeri düşük; `zdl check` gelen isimleri göremediği
  için yanlış "tanımsız isim" hatası verir.
- VS Code ve LSP, PDF 1'in 4. ve 5. aşamalarıdır. Aşama 2'nin kaynağı PDF'ler
  değil, `PLAN.md` ve `README.md` yol haritasıdır.

## 2. Aşama 0 — Taban

### Birinci tur

- [x] Paket adı doğrulaması: `../` ile klasör silme engellendi
- [x] `/tmp/opencode` bağımlılığı kaldırıldı
- [x] `zdl pack` gizli dosyaları dışarıda bırakıyor
- [x] `zdl install` sürüm yükseltebiliyor
- [x] `zdl.toml` yorumları ve listeleri korunuyor

### İkinci tur

**Hata mesajları**
- [x] Ham Python hataları `ZdlRuntimeError` olsun: `-"a"`, `{[1]: 2}`,
      `[1,2][::0]`, `2²`, fonksiyon dışında `return` / `break`, `RecursionError`
- [x] Modül içindeki hatalar doğru dosya adı ve satırı göstersin
- [x] `"{isim}"` içindeki hatalar gerçek satır ve sütunu göstersin
- [x] Lexer hataları `line` / `col` taşısın ve İngilizce olsun
- [x] `already defined` hatası satır göstersin

**Parser**
- [x] Deyimler arasında satır sonu zorunlu olsun (`let x = 1 let y = 2` hata versin)
- [x] `"{a b}"` içindeki fazla token'lar hata versin

**CLI ve import**
- [x] `zdl check` birden çok dosya alsın
- [x] `examples/demo.zd` biçimlendirilsin
- [x] `zdl test`, `sys.exit(0)` ile biten testi başarılı saysın
- [x] `import pack.utils` sonrası `pack.utils.A` çalışsın
- [x] Kurulu paketler projenin alt klasörlerinden de bulunsun

**Paket yöneticisi**
- [x] `1.0.0` etiketi yoksa `v1.0.0` denensin
- [x] Klasör girdisi (`src/`) içeren ZIP'ler kabul edilsin
- [x] `zdl = ">=..."` koşulu denetlensin
- [x] Yedek TOML okuyucu tırnak içindeki `#` karakterini korusun

**Belge ve sürüm**
- [x] `SPEC.md` §4 (`not` ve tekli `-` önceliği) ile §10 (`catch:`) düzeltilsin
- [x] CI eklensin (`.github/workflows/test.yml`; ilk push'ta çalışacak)
- [x] PyInstaller paketi Linux'ta derlensin
- [x] Paket CI'da Windows, macOS ve Linux'ta Python'a erişmeden denendi
- [x] v0.3.0 GitHub Release olarak yayınlandı
- [x] Değişiklikler commit edilsin (`asama-0-taban` dalı)

**Bitti sayılır:** Kapı komutları (§8) temiz bir klonda geçer.

## 3. Aşama 1 — VS Code uzantısı

`vscode-extension/`:
- `package.json`: `.zd` dosya türü, `zdl run ${file}` komutu, ayarlanabilir `zdl.executable`
- `syntaxes/zdl.tmLanguage.json`: renklendirme
- `language-configuration.json`: girinti ve parantez çiftleri
- `snippets/zdl.json`: `fn`, `let`, `var`, `if`, `for`, `class`
- `vsce` ile `.vsix` paketi

- [x] Yazıldı (`asama-1-vscode` dalı); Linux'ta VS Code 1.138 ile denendi
- [ ] Windows'ta `zdl.exe` ile denensin

**Bitti sayılır:** `.vsix` kurulunca `.zd` dosyası renkli açılır ve editörden çalışır.

## 4. Aşama 2 — Küçük dil özellikleri

Sıra önemli: `*args`, decorators'tan önce gelir.

1. **`with expr as x:`** — `__enter__`, gövde, ardından her durumda
   `__exit__(tip, mesaj)`. Dosya nesnesi (`zdl/stdlib.py`) de bunu destekler.
   `with` ayrılmış kelime olur; bu adı değişken olarak kullanan kod bozulur
   ve `CHANGELOG.md`'ye yazılır.
2. **`*args`** — tanımda toplama, çağrıda açma. `parse_params`
   (`zdl/parser.py:346`) ve `_call_function` (`zdl/evaluator.py:678`) değişir.
   `*args` olmadan her fonksiyona uyan bir sarmalayıcı yazılamaz.
3. **Decorators** — `@ad`, `@ad(args)`, `@obj.metot`; `fn` ve `class` öncesinde.
   Alttan yukarıya uygulanır, sonuç bir kez bağlanır. `static fn` / `class fn`
   ile birlikte çalışır; `@staticmethod` / `@classmethod` eklenmez.
4. **Çoklu kalıtım (C3)** — yalnızca `mro` hesabını değiştirmek yetmez:
   - `Class.__init__` (`zdl/evaluator.py:144`) üst sınıf üyelerini alt sınıfa
     kopyalıyor. Bu yüzden elmas kalıtımda `C.f` yerine `A.f` bulunuyor.
     Kopyalama kalkar, arama yalnızca MRO üzerinden yapılır.
   - `super()` tanımlayan sınıfın değil, nesnenin kendi MRO'sunda tanımlayan
     sınıftan sonrasına bakar.
   - `_exec_class` (`:1187`) içindeki tek üst sınıf kısıtı kalkar.

- [x] Tamamlandı (`surum-0.3.0` dalı, `examples/phase21.zd`)

**Bitti sayılır:** Elmas kalıtım, `with` içinde hata ve `return`, iki parametreli
fonksiyonu saran decorator testleri geçer.

## 5. Aşama 3 — `zdl lsp`

`zdl/lsp.py`: stdio üzerinden JSON-RPC 2.0, yalnızca standart kütüphane.

1. **Önce:** `initialize`, `didOpen` / `didChange`, `publishDiagnostics`
   (`checker.py`), `formatting` (`formatter.py`).
2. **Sonra:** gerçek kapsam analizi. Checker şu an bütün isimleri tek kümede
   topluyor; fonksiyon içindeki `let` dışarıda da tanımlı sayılıyor.
3. **Kapsam analiziyle:** `definition`, `hover`, `completion`.

Parser ilk hatada duruyor. Tamamlama yarım kodda da çalışsın diye son geçerli
AST saklanır. Doğru hata konumları için Aşama 0 bitmiş olmalı.

- [x] Tamamlandı (`zdl/lsp.py`, `tests/test_lsp.py`)

**Bitti sayılır:** VS Code yazarken hataları gösterir ve yarım kodda da yanıt verir.

## 6. 0.4'e bırakılanlar

**Tipler** — önce yalnızca sözdizimi: `fn f(x: int) -> bool:` (`ARROW` token'ı
hazır). Çalışma zamanında zorlanmaz. `--strict`, Aşama 3'teki kapsam analizini
kullanır. Varsayılan argüman (`y: str = "a"`) ayrı bir özelliktir.

**Generators**
- Python `yield`, iç içe `exec_stmt` çağrılarını aşamaz. `if`, `for`, `while`,
  `try`, `match` ve `with` için ayrı bir generator yürütücüsü gerekir.
- `_current_class_stack` ortaktır; generator askıya alınırken kaydedilip
  devam ederken geri yüklenmelidir.
- İlk sürümde `yield` yalnızca deyimdir. `yield` ayrılmış kelime olur.
- `list()` builtin'i yok; generator'ı listeye çevirmek için eklenmelidir.

**`async` / `await`** — aynı yürütücünün üzerine kurulur. Kelimeler zaten
ayrılmış. `async for` ve `async with` ilk sürümde yoktur.

**Bitti sayılır:** `try/finally` ve `super()` içinde `yield` testleri geçer.

## 7. Riskler

| Risk | Önlem |
|---|---|
| Checker yeni AST düğümlerini tanımazsa yanlış "tanımsız isim" verir | İsim bağlayan her düğüm `_DeclarationCollector`'a eklenir ve test edilir |
| `zdl fmt` yalnızca girdiyi doğruluyor, çıktıyı değil | Her yeni blok için biçimlendirme testi; ikinci çalıştırma dosyayı değiştirmemeli |
| Satır sonu zorunluluğu mevcut kodu bozabilir | Bütün örnekler çalıştırılır, `CHANGELOG.md`'ye yazılır |
| MRO değişikliği tekli kalıtımı bozabilir | Mevcut sınıf testleri değişmeden geçmeli |

## 8. Kapı kriteri

Her aşamanın sonunda:

```bash
python -m unittest discover -s tests
python main.py check examples/*.zd
python main.py fmt --check examples/*.zd
```

- Başlangıç noktası: 60 test, 21 örnek dosya.
- Her dil özelliği için `examples/` altına örnek, `tests/test_examples.py`
  içindeki `EXPECTED`'a kayıt; `README.md`, `SPEC.md` ve `CHANGELOG.md` güncellemesi.
