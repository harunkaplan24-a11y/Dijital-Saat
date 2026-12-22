# Dijital Duvar Saati

Windows masaüstünde ekranın köşesinde duran dijital saat.

## Özellikler
- Saat, saniye, gün ve tarih gösterimi.
- Sağ tık menüsünden alarm ve hatırlatma ekleme.
- Belirlenen tarih ve saatte not kâğıdı şeklinde hatırlatma penceresi ve zil sesi.
- Saat boyutunu ayarlama ve fareyle sürükleyerek konumunu değiştirme.
- Windows açılışında otomatik başlatma.
- Sabah bilgisayar açıldığında varsayılan olarak **“Günaydın patron”** sesli selamlaması (08:00).
- Varsayılan olarak her gün **17:55'te “İyi akşamlar patron”** sesli selamlaması.
- Sabah ve akşam selamlama saatlerini ayrı ayrı değiştirme veya sesleri kapatma.
- Sesli selamlamalar internet gerektirmeden, Windows'ta kurulu konuşma sesiyle çalışır.
- Ayarlar ve alarmlar `%APPDATA%\\DijitalSaat\\settings.json` dosyasında saklanır.

## Çalıştırma
Python 3.10 veya üzeri kurulu olmalı.

```bash
py -m pip install -r requirements.txt
py main.py
```

## EXE oluşturma
Windows'ta `build.bat` dosyasını çalıştırın. Uygulama `dist/DijitalDuvarSaati.exe` olarak oluşturulur.

Saat üzerinde sağ tıklayarak **Alarm / Hatırlatma** veya **Ayarlar** seçeneklerini açabilirsiniz. Ayarlar penceresinde selamlamaları etkinleştirebilir, kapatabilir ve saatlerini değiştirebilirsiniz. Türkçe ses için Windows'ta Türkçe metin okuma sesinin kurulu olması gerekir.
