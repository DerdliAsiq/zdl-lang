# ZDL — ZeroDay Language

> "Python kadar okunaklı, biraz daha dürüst, biraz daha güçlü."

## Felsefe

1. **Açıklık** — Değişkenin değişip değişmeyeceği kodda görünür (`let` vs `var`)
2. **Dikgenlik** — Az kavram, çok kombinasyon (pipe, range, match bağımsız çalışır)
3. **Kademeli karmaşıklık** — Basit şeyler basit, karmaşık şeyler mümkün

## Anahtar Kelimeler

| ZDL | Python | Not |
|-----|--------|-----|
| `let` | — | Immutable binding |
| `var` | örtük | Mutable binding |
| `fn` | `def` | Fonksiyon |
| `if / elif / else` | aynı | |
| `while / for / in` | aynı | |
| `match / case` | 3.10+ | Pattern matching |
| `return / break / continue` | aynı | |
| `import / from / as` | aynı | |
| `class / pub / self` | `class / _ / self` | `pub` opsiyonel görünürlük |
| `true / false / none` | `True / False / None` | Küçük harf |
| `and / or / not` | aynı | |
| `try / catch / finally / throw` | `try / except / finally / raise` | |
| `async / await` | aynı | Faz 9 |

## Operatörler

| ZDL | Anlam |
|-----|-------|
| `\|>` | Pipe: `x \|> f(a)` → `f(x, a)` |
| `..` | Exclusive range: `0..5` = 0,1,2,3,4 |
| `..=` | Inclusive range: `0..=5` = 0,1,2,3,4,5 |
| `** // %` | Güç, tam bölme, mod |
| `== != < > <= >=` | Karşılaştırma |

## String Interpolation

```zdl
let name = "World"
print("Hello, {name}!")
print("1 + 1 = {1 + 1}")
print("Literal: {{name}}")    # → Literal: {name}
```

> Not: Bu dosya ilk tasarım notlarıdır. `import` ve `pub` v0.2.0'da
> uygulandı; `async / await` v0.3 için planlandı. Güncel durum için
> `README.md` ve `CHANGELOG.md` dosyalarına bakın.