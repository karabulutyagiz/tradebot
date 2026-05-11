# TradeBot

TradeBot, Binance TR ve BtcTurk arasindaki TRY paritelerinde fiyat farklarini izleyen, arbitraj firsatlarini hesaplayan ve uygun kosullarda islem akisi olusturabilen Python tabanli bir kripto arbitraj botudur.

Proje, is basvurularinda backend/Python gelistirme, API entegrasyonu, konfigurable servis tasarimi, risk kontrolleri ve moduler proje yapisi becerilerini gostermek amaciyla hazirlanmistir.

> Not: Bu proje egitim ve portfolyo amaclidir. Finansal tavsiye degildir. Varsayilan olarak test modunda calisir.

## One Cikanlar

- Binance TR ve BtcTurk icin ayri exchange wrapper yapisi
- Cross-exchange fiyat izleme ve spread hesaplama
- Komisyonlari hesaba katan net kar/firsat analizi
- Transfer beklemeden es zamanli al-sat stratejisi modeli
- Test modu ile gercek emir gondermeden calisma
- Gunluk islem limiti, cooldown ve minimum kar esigi kontrolleri
- Telegram bildirim entegrasyonu
- YAML ve environment variable tabanli konfigrasyon
- Moduler klasor yapisi ve genisletilebilir exchange mimarisi

## Teknolojiler

- Python 3
- ccxt
- requests
- PyYAML
- python-dotenv
- Telegram Bot API

## Proje Mimarisi

```text
tradebot/
├── config/
│   └── settings.yaml          # Bot ayarlari ve risk parametreleri
├── src/
│   ├── core/
│   │   ├── executor.py        # Islem akisi ve emir yonetimi
│   │   ├── opportunity_finder.py
│   │   └── price_monitor.py
│   ├── exchanges/
│   │   ├── base.py            # Ortak exchange arayuzu
│   │   ├── binancetr.py       # Binance TR entegrasyonu
│   │   └── btcturk.py         # BtcTurk entegrasyonu
│   ├── notifications/
│   │   └── telegram.py        # Telegram bildirimleri
│   └── utils/
│       ├── helpers.py
│       └── logger.py
├── demo.py                    # API anahtari gerektirmeyen demo akis
├── main.py                    # Uygulama giris noktasi
├── requirements.txt
└── README.md
```

## Calisma Mantigi

Bot iki borsadan fiyat verilerini alir, ayni parite icin alis/satis fiyatlarini karsilastirir ve komisyon sonrasi net spread hesaplar.

Ornek senaryo:

```text
BtcTurk satis fiyati:    12.10 TRY
Binance TR alis fiyati: 12.00 TRY

Ayni anda:
- BtcTurk uzerinden satis emri
- Binance TR uzerinden alis emri

Amac:
- Transfer suresi beklemeden fiyat farkindan yararlanmak
- Borsalar arasindaki bakiye dagilimini izlemek
- Risk parametreleri disinda islem yapmamak
```

## Kurulum

```bash
git clone https://github.com/karabulutyagiz/tradebot.git
cd tradebot
pip install -r requirements.txt
cp .env.example .env
```

`.env` dosyasini kendi API bilgilerinizle doldurun:

```env
BINANCETR_API_KEY=your_binancetr_api_key_here
BINANCETR_API_SECRET=your_binancetr_api_secret_here

BTCTURK_API_KEY=your_btcturk_api_key_here
BTCTURK_API_SECRET=your_btcturk_api_secret_here

TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_CHAT_ID=your_telegram_chat_id_here
```

## Konfigrasyon

Bot davranislari `config/settings.yaml` uzerinden yonetilir.

Onemli parametreler:

| Parametre | Aciklama |
|-----------|----------|
| `test_mode` | `true` ise gercek islem gonderilmez |
| `min_profit_threshold` | Minimum net kar esigi |
| `trade_amount_try` | Islem basina TRY tutari |
| `max_daily_trades` | Gunluk maksimum islem sayisi |
| `cooldown_seconds` | Islemler arasi bekleme suresi |
| `max_imbalance_percent` | Borsalar arasi maksimum bakiye dengesizligi |

## Calistirma

API anahtari gerektirmeyen demo akis:

```bash
python3 demo.py
```

Ana uygulama:

```bash
python3 main.py
```

## Guvenlik Notlari

- `.env` dosyasi repoya dahil edilmez.
- API key ve secret bilgileri yalnizca environment variable olarak okunur.
- Gercek islem yapmadan once `test_mode: true` ile davranislar test edilmelidir.
- Borsa API anahtarlarina minimum gerekli yetkiler verilmelidir.
- Withdrawal/para cekme yetkisi olan API anahtarlari kullanilmamalidir.

## Gelistirme Notlari

Bu projede amac yalnizca arbitraj fikrini kodlamak degil, ayni zamanda surdurulebilir bir servis yapisi kurmaktir.

Uygulanan yaklasimlar:

- Exchange entegrasyonlarini ortak bir base class arkasinda toplama
- Is mantigini `core` katmaninda API detaylarindan ayirma
- Risk parametrelerini kod yerine config dosyasindan yonetme
- Bildirim mekanizmasini ana arbitraj akisi disinda tutma
- Demo moduyla projeyi API anahtari olmadan incelenebilir hale getirme

## Yol Haritasi

- Unit test kapsamlarini genisletmek
- Dockerfile eklemek
- Structured logging destegi eklemek
- Backtesting modu gelistirmek
- Web tabanli izleme paneli eklemek

## Sorumluluk Reddi

Bu proje portfolyo ve egitim amaclidir. Kripto para islemleri yuksek risk icerir. Bu kodun kullanimi sonucunda olusabilecek finansal kayiplardan proje sahibi sorumlu degildir.
