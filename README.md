# TradeBot - Kripto Arbitraj Botu

Binance TR ve BtcTurk borsaları arası cross-exchange arbitraj fırsatlarını tespit eden bot. **Transfer'siz arbitraj** - aynı anda iki borsada işlem yapar.

## Özellikler

- **Cross-Exchange Arbitraj**: Binance TR ↔ BtcTurk arası fiyat farklarından yararlanma
- **Transfer'siz İşlem**: Aynı anda AL + SAT, transfer bekleme süresi yok
- **TRY Pariteleri**: Her iki borsa da TRY kullanıyor, dönüşüm gereksiz
- **Bakiye Takibi**: Her iki borsada coin/TRY bakiyesi izleme
- **Denge Uyarısı**: %20+ bakiye dengesizliğinde Telegram bildirimi
- **Telegram Bildirimleri**: Fırsat ve işlem bildirimleri
- **Test Modu**: Varsayılan açık (gerçek işlem yapmaz)
- **Risk Yönetimi**: Cooldown, günlük işlem limiti

## Komisyonlar

| Borsa | Maker | Taker |
|-------|-------|-------|
| Binance TR | %0.10 | %0.10 |
| BtcTurk | %0.09 | %0.19 |
| **Toplam (Çift Yönlü)** | - | **%0.29** |

**Minimum karlı spread: %0.35+**

## Kurulum

```bash
cd tradebot

# Bağımlılıkları yükle
pip install -r requirements.txt

# .env dosyasını oluştur
cp .env.example .env
# .env dosyasını düzenleyerek API key'leri gir
```

## Yapılandırma

`.env` dosyasına aşağıdaki değerleri girin:

```
BINANCETR_API_KEY=your_api_key
BINANCETR_API_SECRET=your_api_secret

BTCTURK_API_KEY=your_api_key
BTCTURK_API_SECRET=your_api_secret

TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

`config/settings.yaml` dosyasından bot ayarlarını özelleştirebilirsiniz:

- `test_mode`: `true` ise gerçek işlem yapmaz
- `min_profit_threshold`: Minimum kar oranı (varsayılan: 0.0035 = %0.35)
- `trade_amount_try`: İşlem başına TRY miktarı (varsayılan: 1000)
- `max_imbalance_percent`: Maksimum bakiye dengesizliği (varsayılan: 0.20 = %20)

## Çalıştırma

```bash
cd tradebot

# Demo (API key gerektirmez)
python3 demo.py

# Tam bot (API key gerekli)
python3 main.py
```

## Transfer'siz Arbitraj Stratejisi

```
Fırsat: BtcTurk'te XRP 12.10 TL, Binance TR'de 12.00 TL

Aynı Anda:
├── BtcTurk:   100 XRP SAT @ 12.10 TL  → 1,210 TL kazan
└── BinanceTR: 100 XRP AL  @ 12.00 TL  → 1,200 TL harca

Net Kar (komisyon sonrası): ~6.6 TL
Süre: Anlık (transfer yok)
```

### Avantajlar

| Özellik | Transfer'li | Transfer'siz |
|---------|-------------|--------------|
| Süre | 5-30 dk | Anlık |
| Transfer ücreti | Var | Yok |
| Fırsat kaybı | Yüksek | Düşük |

### Başlangıç Bakiyesi Önerisi

| Borsa | TRY | XRP |
|-------|-----|-----|
| Binance TR | 10.000 TL | 500 adet |
| BtcTurk | 10.000 TL | 500 adet |

## Günlük Kar Tahmini (20.000 TL sermaye)

| İşlem Sayısı | Tek Kar | Günlük Kar |
|--------------|---------|------------|
| 10 | ~7 TL | ~70 TL |
| 20 | ~7 TL | ~140 TL |
| 40 | ~7 TL | ~280 TL |

## Proje Yapısı

```
tradebot/
├── config/
│   └── settings.yaml      # Bot ayarları
├── src/
│   ├── exchanges/         # Borsa API wrapper'ları
│   │   ├── binancetr.py   # Binance TR
│   │   └── btcturk.py     # BtcTurk
│   ├── core/              # Fiyat izleme, fırsat bulma, işlem
│   ├── notifications/     # Telegram bildirimleri
│   └── utils/             # Yardımcı fonksiyonlar
├── demo.py                # Demo (API key gerektirmez)
├── main.py                # Ana dosya
└── requirements.txt       # Bağımlılıklar
```

## Uyarı

- **Test modunda** başlayın ve sistemi anlayana kadar gerçek para kullanmayın
- API key'lerinizi asla paylaşmayın veya commit etmeyin
- Arbitraj risk içerir, kendi sorumluluğunuzda kullanın
