# ZDL Kurulum Rehberi

## 1. Python gerektirmeyen paket (önerilen son kullanıcı yolu)

[Son sürüm sayfasından](https://github.com/DerdliAsiq/zdl-lang/releases/latest)
işletim sisteminize uygun dosyayı indirin.

### Windows

1. `zdl-setup-windows-x64.exe` dosyasını indirip açın. Dosya imzalı olmadığı için
   SmartScreen uyarırsa **Ek bilgi → Yine de çalıştır** deyin.
2. Kurulumu tamamlayın. Yönetici izni gerekmez; `zdl` PATH'e eklenir.
3. **Yeni** bir CMD penceresi açıp `zdl --version` yazın. (Açık pencereler ve VS Code
   eski PATH'i görür; kapatıp açın.)

Kaldırmak için: Ayarlar → Uygulamalar → ZDL.

Kurulan sürüm PyPy ile gelir ve hızlıdır. `zdl-windows-x64.exe` ise kurulumsuz, küçük
sürümdür: çift tıklayınca doğrudan ZDL'nin etkileşimli ekranı açılır, PATH'e bir şey eklenmez
ve programlar daha yavaş çalışır.

### Linux ve macOS

| Platform | Hızlı paket (önerilen) | Tek dosya (küçük, daha yavaş) |
|----------|------------------------|-------------------------------|
| Linux (x64) | `zdl-fast-linux-x64.tar.gz` | `zdl-linux-x64` |
| macOS (Apple Silicon) | `zdl-fast-macos-arm64.tar.gz` | `zdl-macos-arm64` |

Hızlı paketi bir klasöre açıp `zdl` dosyasına PATH'teki bir klasörden bağlantı verin:

```bash
mkdir -p ~/.local/lib/zdl ~/.local/bin
tar xzf zdl-fast-linux-x64.tar.gz -C ~/.local/lib/zdl
ln -sf ~/.local/lib/zdl/zdl ~/.local/bin/zdl
```

Tek dosyayı seçerseniz adını `zdl` yapıp PATH'teki bir klasöre koyun ve çalıştırma izni verin:
`chmod +x zdl`.

Python kurulumu **gerekmez**; gereken her şey paketin içindedir.

```bash
zdl --version
zdl run main.zd
zdl main.zd          # kısa yol
```

Paketlerin nasıl derlendiği aşağıda, bölüm 3'te.

## 2. Kaynak koddan (geliştirici)

Gereksinim: **Python 3.10+**, harici bağımlılık yok.

```bash
git clone https://github.com/DerdliAsiq/zdl-lang.git
cd zdl-lang
python main.py --version
python -m unittest discover -s tests -v
```

İsteğe bağlı olarak konsol komutu:

```bash
pip install -e .
zdl --help
```

## 3. Python'sız paket üretme (PyInstaller)

```bash
pip install -e ".[build]"
python scripts/build.py
```

Betik `zdl.spec` ile `dist/zdl` (Windows'ta `dist/zdl.exe`) üretir ve
`--version` + `run examples/demo.zd` duman testlerini çalıştırır.
Dağıtım için Windows, Linux ve macOS üzerinde ayrı ayrı derleyin ve her
paketi kendi işletim sisteminde test edin.

### Hızlı paket (PyPy)

```bash
pypy3 scripts/build_fast.py
python benchmarks/run.py --zdl dist/fast/zdl
```

`dist/fast/` klasörünü üretir: başlatıcı, `runtime/` (PyPy) ve `app/` (ZDL). Windows'ta
başlatıcı için `gcc` (MinGW) gerekir.

### Paketlenmiş sürümde modül ve kitabxana yolları

`import` arama sırası (`SPEC.md` §11):

1. Çalıştırılan `.zd` dosyasının dizini
2. Geçerli çalışma dizini
3. Proje kökündeki `.zdl/lib/<paket>/src/` (`.zdlib` ile kurulan kitabxanalar)
4. `sys._MEIPASS` (PyInstaller tek dosya paketinin geçici çıkarma dizini)

Kullanıcı `.zd` dosyaları ve `.zdl/lib/` klasörü çalışma dizininde kalır;
paket güncellense bile kaynak kodlarınız kaybolmaz.

`import gui` pencere/çizim köprüsü `tkinter` gerektirir: CPython ile çalışan tek dosya
paketinde (`zdl-linux-x64`, `zdl-windows-x64.exe`, `zdl-macos-arm64`) bulunur;
PyPy'lı `zdl-fast-*` paketinde `_tkinter` olmadığı için kullanılamaz.

## 4. Kitabxana paketleri (.zdlib)

```bash
zdl pack mylib/                             # mylib-1.2.0.zdlib üretir
zdl add github:istifadeci/json-tools@1.2.0  # sabit sürüm + SHA256
zdl install                                 # zdl.toml bağımlılıkları
zdl list
zdl remove json-tools
```

`zdl pack` her arşivin içine `SHA256SUMS` (dosyaların özetleri) koyar ve yanında
`<ad>-<sürüm>.zdlib.sha256` (arşivin özeti) üretir. Kurulumda iç özetler, GitHub
indirmesinde varsa `.sha256` asset'i doğrulanır; değiştirilmiş arşiv reddedilir.

Ayrıntılar: `SPEC.md` §11–12 ve `PLAN.md` kitabxana bölümü.

## 5. VS Code uzantısı

Paketleme (Node.js gerekir) ve kurulum:

```bash
cd vscode-extension
npm ci
npx @vscode/vsce package
code --install-extension zdl-lang-0.6.0.vsix
```

Hata gösterimi ve tamamlama için ZDL 0.3.0 veya yenisi gerekir (`zdl lsp`).
`zdl` PATH'te değilse VS Code ayarlarında `zdl.executable` değerine tam yolunu yazın.

Uzantıyı değiştirdikten sonra gerçek VS Code içinde denemek için
(`ZDL_EXE`: `zdl` programının tam yolu). Depo kökünden çalıştırın; başarılıysa
çıktıda `SMOKE OK` görünür:

```bash
ZDL_EXE="$(command -v zdl)" code --verbose --user-data-dir "$(mktemp -d)" --extensions-dir "$(mktemp -d)" --disable-workspace-trust --skip-welcome --disable-gpu \
  --extensionDevelopmentPath="$PWD/vscode-extension" \
  --extensionTestsPath="$PWD/vscode-extension/test/smoke.js"
```
