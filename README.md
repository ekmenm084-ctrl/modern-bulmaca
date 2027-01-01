# Modern Bulmaca — Işıl

5 kare bulmaca kategorisi (*Artı, Çapraz, Hat, Üç renk, Karma*) ve 8 konulu, sonsuz bölümlü yeni **Kelime Bulmacası** sisteminden oluşan bulmaca oyunu.

## Özellikler

- **Kare Bulmacalar:** *Artı, Hat, Üç renk, Karma* kategorileri, kıvrımlı yol haritası, yıldız/puan sistemi, süre ve hamle sınırları, günlük görevler ve başarımlar.
- **Çapraz Bulmaca (Crossword):** Doğrudan açık; *Karma* + 8 konu, yatay ve dikey kesişen numaralı ızgara, kıvrımlı yol haritası, tüm ipuçları listesi ve 29 harfli düz Türkçe klavye.
- **Kelime Bulmacası (8 Konu • Sonsuz Bölüm):** Matematik, Biyoloji, Genel Kültür, Hayvanlar, Kimya, Coğrafya, Tarih ve Teknoloji.
  - Her konuda 10 bulmacalık sonsuz ana bölümler, kademeli zorluk ve harf sayısı eğrisi (5'ten 10+ harfe).
  - Akıllı kelime seçimi, 3 yıldız sistemi, seri bonusu, bölüm tamamlama ödülleri, puan/ipucu harf açma ve detaylı istatistikler.
  - Genişletilebilir veri tabanlı kelime havuzu: `word_bank.json` (800 doğrulanmış Türkçe kelime — her konuda 100 benzersiz kelime, 6 alt konu, 10 bölüm boyunca sıfır tekrar).

## Çalıştırma

- **Web / Mobil Tarayıcı:** `isil-bulmaca.html` dosyasını tarayıcıda aç.
- **Masaüstü Python (Kurulumsuz):**
  ```bash
  python isil_bulmaca.py
  ```
  İlerleme otomatik olarak kullanıcı dizinindeki `.isil_bulmaca_save.json` dosyasına kaydedilir.
