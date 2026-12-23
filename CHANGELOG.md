# Changelog

ZDL'nin sürüm geçmişi. Format: [Keep a Changelog](https://keepachangelog.com/tr/1.1.0/).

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
