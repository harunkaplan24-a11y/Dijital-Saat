# Dijital Duvar Saati

Windows masaüstünde ekranın köşesinde duran dijital saat.

## Özellikler
- Saat, saniye, gün ve tarih gösterimi.
- Sağ tık menüsünden alarm ve hatırlatma ekleme.
- Belirlenen tarih ve saatte not kâğıdı şeklinde hatırlatma penceresi ve zil sesi.
- Saat boyutunu ayarlama.
- Fareyle sürükleyerek ekrandaki konumunu değiştirme.
- Windows açılışında otomatik başlatma seçeneği.
- Ayarlar ve alarmlar `%APPDATA%\\DijitalSaat\\settings.json` dosyasında saklanır.

## Çalıştırma
Python 3.10 veya üzeri kurulu olmalı.

```bash
py -m pip install -r requirements.txt
py main.py
```

## EXE oluşturma
Windows'ta `build.bat` dosyasını çalıştırın. Uygulama `dist/DijitalDuvarSaati.exe` olarak oluşturulur.

Saat üzerinde sağ tıklayarak **Alarm / Hatırlatma** veya **Ayarlar** seçeneklerini açabilirsiniz. Saat sol tuşla sürüklenebilir.
