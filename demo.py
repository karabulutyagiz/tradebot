#!/usr/bin/env python3
"""
Demo script - API key gerektirmez, sadece public API'leri kullanarak
Binance TR ve BtcTurk arasi fiyat farklarini gosterir.
Transfer'siz arbitraj - ayni anda iki borsada islem.
"""
import urllib.request
import urllib.error
import json
import time
from datetime import datetime
from typing import Dict, Optional


class DemoArbitrageBot:
    def __init__(self):
        self.running = True
        
        self.symbols = ["BTC", "ETH", "SOL", "XRP", "DOGE"]
        
        self.binance_tr_symbols = {
            "BTC": "BTCUSDT",
            "ETH": "ETHUSDT",
            "SOL": "SOLUSDT",
            "XRP": "XRPUSDT",
            "DOGE": "DOGEUSDT",
        }
        
        self.btcturk_symbols = {
            "BTC": "BTC_TRY",
            "ETH": "ETH_TRY",
            "SOL": "SOL_TRY",
            "XRP": "XRP_TRY",
            "DOGE": "DOGE_TRY",
        }
        
        self.fees = {
            "binancetr": {"maker": 0.001, "taker": 0.001},
            "btcturk": {"maker": 0.0009, "taker": 0.0019},
        }
        
    def _fetch_json(self, url: str) -> Optional[Dict]:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                return json.loads(resp.read().decode())
        except Exception as e:
            print(f"Fetch error: {e}")
            return None
        
    def get_binancetr_price(self, symbol: str) -> Optional[Dict]:
        try:
            url = f"https://api.binance.tr/api/v3/ticker/bookTicker?symbol={symbol}"
            data = self._fetch_json(url)
            if data:
                return {
                    "bid": float(data.get("bidPrice", 0)),
                    "ask": float(data.get("askPrice", 0)),
                }
        except Exception as e:
            print(f"Binance TR error: {e}")
        return None
        
    def get_btcturk_price(self, symbol: str) -> Optional[Dict]:
        try:
            url = f"https://api.btcturk.com/api/v2/ticker?pair={symbol}"
            data = self._fetch_json(url)
            if data and data.get("success") and data.get("data"):
                ticker = data["data"][0]
                return {
                    "bid": float(ticker.get("bid", 0)),
                    "ask": float(ticker.get("ask", 0)),
                }
        except Exception as e:
            print(f"BtcTurk error: {e}")
        return None
        
    def calculate_arbitrage(
        self,
        buy_price: float,
        sell_price: float,
        buy_fee: float,
        sell_fee: float
    ) -> float:
        effective_buy = buy_price * (1 + buy_fee)
        effective_sell = sell_price * (1 - sell_fee)
        return (effective_sell - effective_buy) / effective_buy
        
    def run(self):
        print("=" * 70)
        print("  DEMO ARBITRAJ BOT - Binance TR <-> BtcTurk")
        print("  API Key GEREKMİYOR - Sadece fiyat izleme")
        print("  Transfer'siz: Ayni anda AL + SAT")
        print("=" * 70)
        print()
        
        print(f"Komisyonlar:")
        print(f"  Binance TR: Maker %0.10 | Taker %0.10")
        print(f"  BtcTurk:    Maker %0.09 | Taker %0.19")
        print(f"  Toplam:     %0.29 (cift yonlu)")
        print()
        
        iteration = 0
        while self.running:
            iteration += 1
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Tarama #{iteration}")
            print("-" * 70)
            
            opportunities = []
            
            for coin in self.symbols:
                binancetr_symbol = self.binance_tr_symbols[coin]
                btcturk_symbol = self.btcturk_symbols[coin]
                
                binancetr_data = self.get_binancetr_price(binancetr_symbol)
                btcturk_data = self.get_btcturk_price(btcturk_symbol)
                
                if not binancetr_data or not btcturk_data:
                    print(f"  {coin}: Veri alinamadi")
                    continue
                    
                binancetr_buy_fee = self.fees["binancetr"]["taker"]
                binancetr_sell_fee = self.fees["binancetr"]["taker"]
                btcturk_buy_fee = self.fees["btcturk"]["taker"]
                btcturk_sell_fee = self.fees["btcturk"]["taker"]
                
                profit_bt_to_btrx = self.calculate_arbitrage(
                    btcturk_data["ask"],
                    binancetr_data["bid"],
                    btcturk_buy_fee,
                    binancetr_sell_fee
                )
                
                profit_btrx_to_bt = self.calculate_arbitrage(
                    binancetr_data["ask"],
                    btcturk_data["bid"],
                    binancetr_buy_fee,
                    btcturk_sell_fee
                )
                
                best_profit = max(profit_bt_to_btrx, profit_btrx_to_bt)
                
                if best_profit >= 0.0035:
                    emoji = "[KARLI]"
                elif best_profit >= 0:
                    emoji = "[DUSUK]"
                else:
                    emoji = "[ZARAR]"
                
                direction = ""
                if profit_btrx_to_bt > profit_bt_to_btrx:
                    direction = "BinanceTR->BtcTurk"
                else:
                    direction = "BtcTurk->BinanceTR"
                
                print(f"  {coin}/TRY:")
                print(f"    BinanceTR: Alis {binancetr_data['ask']:,.2f} | Satis {binancetr_data['bid']:,.2f}")
                print(f"    BtcTurk:   Alis {btcturk_data['ask']:,.2f} | Satis {btcturk_data['bid']:,.2f}")
                print(f"    {emoji} En iyi: {best_profit*100:+.3f}% ({direction})")
                
                if best_profit >= 0.0035:
                    buy_price = binancetr_data["ask"] if profit_btrx_to_bt > profit_bt_to_btrx else btcturk_data["ask"]
                    sell_price = btcturk_data["bid"] if profit_btrx_to_bt > profit_bt_to_btrx else binancetr_data["bid"]
                    opportunities.append({
                        "coin": coin,
                        "profit": best_profit,
                        "direction": direction,
                        "buy_price": buy_price,
                        "sell_price": sell_price,
                    })
                    
            if opportunities:
                print("\n" + "=" * 70)
                print("  *** ARBITRAJ FIRSATLARI (min %0.35) ***")
                print("=" * 70)
                for opp in sorted(opportunities, key=lambda x: x["profit"], reverse=True):
                    print(f"  >>> {opp['coin']}: %{opp['profit']*100:.2f} kar")
                    print(f"      Yon: {opp['direction']}")
                    print(f"      Alis: {opp['buy_price']:,.2f} TRY")
                    print(f"      Satis: {opp['sell_price']:,.2f} TRY")
                    
                    trade_amount = 1000
                    coin_amount = trade_amount / opp['buy_price']
                    gross_profit = coin_amount * (opp['sell_price'] - opp['buy_price'])
                    net_profit = gross_profit * (1 - 0.0029)
                    print(f"      {trade_amount} TL ile: ~{net_profit:.2f} TL kar")
                    print()
            else:
                print(f"\n  [BEKLE] Karli firsat yok (min %0.35 gerekli)")
                
            print("\n  5 saniye sonra tekrar taranacak... (Ctrl+C ile cikis)")
            
            try:
                time.sleep(5)
            except KeyboardInterrupt:
                self.running = False
                print("\n\nDurduruluyor...")
                    
        print("\nDemo sona erdi.")


def main():
    bot = DemoArbitrageBot()
    try:
        bot.run()
    except KeyboardInterrupt:
        print("\n\nGule gule!")


if __name__ == "__main__":
    main()
