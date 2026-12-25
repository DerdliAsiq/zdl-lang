# ZDL — VS Code uzantısı

ZDL (`.zd`) dosyaları için:

- Renklendirme (`"{ad}"` içindeki ifadeler dahil), girinti ve parantez kuralları
- Kod kalıpları: `fn`, `let`, `var`, `if`, `ifelse`, `for`, `with`, `class`
- Yazarken hata gösterimi, tamamlama, tanıma gitme, üzerine gelince bilgi ve
  biçimlendirme (`zdl lsp`; ZDL 0.3.0 veya yenisi gerekir)
- **ZDL: Dosyayı Çalıştır** komutu ve editörün sağ üstünde ▷ düğmesi

## Ayar

`zdl.executable`: ZDL programının adı veya tam yolu. Varsayılan `zdl`, yani
PATH'te aranır. PATH'te değilse tam yolu yaz, örneğin `C:\zdl\zdl.exe`.

Program, açık klasörün içinde çalışır. Klasör açık değilse ev dizininde çalışır;
`open("a.txt")` gibi göreli yollar için projeyi klasör olarak aç.

Güvenilmeyen klasörlerde program çalıştırılmaz ve dil sunucusu başlatılmaz.
