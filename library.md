🎯 ZDL İçin Sonraki 3 Kütüphane — Öneri

math, random, time zaten var. Sıradaki 3 modül için gerçek program yazma kriterine göre değerlendirdim:
#	Modül	Neden İlk?	Zorluk
1	re	Metin işleme evrensel — hemen her program	⭐⭐
2	datetime	Zaman kavramı olmadan gerçek program yok	⭐⭐
3	collections	Counter, defaultdict, deque — algoritma dersi için altın	⭐⭐⭐

📚 Python Kütüphaneleri — İsim + Kısa Özet
🔤 Metin İşleme
Modül	Ne yapar?
re	Düzenli ifadeler (regex)
string	String sabitleri (ascii_letters, digits, punctuation)
textwrap	Metni satırlara böl, girinti ver
difflib	İki metin arasındaki farkı bul
unicodedata	Unicode karakter özellikleri
📅 Tarih ve Zaman
Modül	Ne yapar?
datetime	Tarih, saat, fark hesaplama
zoneinfo	Saat dilimleri
calendar	Takvim hesaplamaları
📦 Veri Yapıları
Modül	Ne yapar?
collections	Counter, defaultdict, deque, OrderedDict
heapq	Öncelik kuyruğu (min-heap)
bisect	Sıralı listede ikili arama
array	Verimli sayı dizileri
enum	Sabit değer kümeleri
dataclasses	Otomatik __init__/__repr__
typing	Tip ipuçları
🔁 Fonksiyonel
Modül	Ne yapar?
itertools	chain, product, combinations, groupby
functools	reduce, partial, lru_cache, wraps
operator	Operatörleri fonksiyon olarak (add, mul, lt)
📁 Dosya ve Yol
Modül	Ne yapar?
os	Dosya sistemi, ortam değişkenleri
os.path	Yol birleştirme, kontrol
pathlib	Nesne yönelimli yollar (Path)
shutil	Dosya kopyala, taşı, sil
glob	Desenle dosya bul (*.zd)
tempfile	Geçici dosya/klasör
io	Bellek içi dosya (StringIO, BytesIO)
📊 Veri Formatları
Modül	Ne yapar?
json	JSON oku/yaz
csv	CSV oku/yaz
configparser	INI dosyaları
tomllib	TOML oku (3.11+)
xml.etree	XML parse
sqlite3	SQLite veritabanı
pickle	Python nesnesi serialize (⚠️ güvenlik riski)
🧮 Matematik
Modül	Ne yapar?
math	Trigonometri, log, sabitler ✅ (var)
cmath	Karmaşık sayı matematik
decimal	Hassas ondalık aritmetik
fractions	Kesirli sayılar
statistics	Ortalama, medyan, mod, stdev
random	Rastgele sayı ✅ (var)
🌐 Ağ
Modül	Ne yapar?
socket	Ham TCP/UDP
http.client	HTTP isteği
urllib	URL aç, parse et
http.server	Basit web sunucusu
smtplib	E-posta gönder
ftplib	FTP
ssl	TLS/SSL
⚡ Eşzamanlılık
Modül	Ne yapar?
threading	Thread'ler
multiprocessing	Paralel süreçler
asyncio	Async/await
concurrent.futures	Thread/process havuzu
queue	Thread-güvenli kuyruk
🖥️ Sistem
Modül	Ne yapar?
sys	argv, platform, exit, stdin/stdout
subprocess	Dış komut çalıştır
platform	İşletim sistemi bilgisi
signal	Sinyaller (SIGINT vb.)
argparse	Komut satırı argüman parse
logging	Log sistemi
getpass	Şifre girişi (gizli)
time	Zaman, uyku, ölçüm ✅ (var)
🎨 Çıktı ve Görsel
Modül	Ne yapar?
pprint	Güzel yazdırma (pretty print)
colorama	Terminal renkleri
turtle	Çizim (eğitim)
tkinter	GUI (masaüstü)
🔐 Güvenlik / Kripto
Modül	Ne yapar?
hashlib	MD5, SHA, hash
hmac	HMAC
secrets	Kriptografik rastgele
base64	Base64 encode/decode
🧪 Test ve Geliştirme
Modül	Ne yapar?
unittest	Birim test
doctest	Docstring test
pdb	Debugger
timeit	Kod süresi ölç
traceback	Hata izleme
inspect	Nesne inceleme
🗜️ Sıkıştırma
Modül	Ne yapar?
gzip	Gzip dosyaları
zipfile	ZIP arşivleri
tarfile	TAR arşivleri
zlib	Düşük seviye sıkıştırma
🎯 ZDL İçin Öncelik Sırası (Özet)
Öncelik	Modül	Neden?
1	re	Metin işleme evrensel
2	datetime	Zaman kaçınılmaz
3	collections	Counter, defaultdict, deque
4	itertools	Pipe + fonksiyonel
5	pathlib	Dosya yolları (modern)
6	csv	Veri dosyaları
7	statistics	Basit istatistik
8	hashlib / base64	Kripto temelleri
9	os (geniş)	Sistem bilgisi (zaten var, genişlet)
10	logging	Uygulama logu

Atla: socket, asyncio, threading, sqlite3, pickle, tkinter, turtle — v0.6+ veya hiç.

Ekle (v0.4): re, datetime
Ekle (v0.5): collections, itertools
Ekle (v0.6): pathlib, csv, statistics
