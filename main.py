#!/usr/bin/env python3
import asyncio
import signal
import sys
from typing import Dict, Optional
from datetime import datetime

from src.exchanges.base import BaseExchange
from src.exchanges.binancetr import BinanceTRExchange
from src.exchanges.btcturk import BtcTurkExchange
from src.core.price_monitor import PriceMonitor
from src.core.opportunity_finder import OpportunityFinder
from src.core.executor import TradeExecutor
from src.notifications.telegram import TelegramNotifier
from src.utils.helpers import Config
from src.utils.logger import setup_logger, get_logger


class TradeBot:
    def __init__(self, config_path: str = "config/settings.yaml"):
        self.config = Config(config_path)
        self.logger = setup_logger(
            "tradebot",
            level=self.config.get("logging.level", "INFO"),
            log_file=self.config.get("logging.file"),
            max_size_mb=self.config.get("logging.max_size_mb", 100),
            backup_count=self.config.get("logging.backup_count", 5)
        )
        
        self.exchanges: Dict[str, BaseExchange] = {}
        self.balances: Dict[str, Dict[str, float]] = {}
        self.price_monitor: Optional[PriceMonitor] = None
        self.opportunity_finder: Optional[OpportunityFinder] = None
        self.executor: Optional[TradeExecutor] = None
        self.telegram: Optional[TelegramNotifier] = None
        
        self._running = False
        self._opportunities_checked = 0
        self._last_imbalance_warning: Optional[datetime] = None
        
    async def _setup_exchanges(self) -> bool:
        binancetr_config = self.config.get("exchanges.binancetr", {})
        btcturk_config = self.config.get("exchanges.btcturk", {})
        
        if binancetr_config.get("enabled", True):
            binancetr = BinanceTRExchange(
                api_key=Config.get_env("BINANCETR_API_KEY", "") or "",
                api_secret=Config.get_env("BINANCETR_API_SECRET", "") or "",
                testnet=binancetr_config.get("testnet", False),
                fees=binancetr_config.get("fees")
            )
            
            if await binancetr.connect():
                self.exchanges["binancetr"] = binancetr
                self.logger.info("Binance TR connected successfully")
            else:
                self.logger.error("Failed to connect to Binance TR")
                return False
                
        if btcturk_config.get("enabled", True):
            btcturk = BtcTurkExchange(
                api_key=Config.get_env("BTCTURK_API_KEY", "") or "",
                api_secret=Config.get_env("BTCTURK_API_SECRET", "") or "",
                testnet=btcturk_config.get("testnet", False),
                fees=btcturk_config.get("fees")
            )
            
            if await btcturk.connect():
                self.exchanges["btcturk"] = btcturk
                self.logger.info("BtcTurk connected successfully")
            else:
                self.logger.error("Failed to connect to BtcTurk")
                return False
                
        return True
        
    async def _fetch_balances(self) -> None:
        for name, exchange in self.exchanges.items():
            try:
                balances = await exchange.get_balance()
                self.balances[name] = {}
                
                for bal in (balances if isinstance(balances, list) else [balances]):
                    if hasattr(bal, 'currency') and hasattr(bal, 'total'):
                        self.balances[name][bal.currency] = {
                            "free": bal.free,
                            "total": bal.total
                        }
                        
                self.logger.info(f"{name} balances: {self.balances[name]}")
            except Exception as e:
                self.logger.error(f"Failed to fetch {name} balances: {e}")
                
    def _check_imbalance(self, coin: str) -> Optional[float]:
        binancetr_bal = self.balances.get("binancetr", {}).get(coin, {}).get("total", 0)
        btcturk_bal = self.balances.get("btcturk", {}).get(coin, {}).get("total", 0)
        
        total = binancetr_bal + btcturk_bal
        if total == 0:
            return None
            
        imbalance = abs(binancetr_bal - btcturk_bal) / total
        return imbalance
        
    def _setup_components(self) -> None:
        symbols = {
            "binancetr": self.config.get("exchanges.binancetr.symbols", []),
            "btcturk": self.config.get("exchanges.btcturk.symbols", [])
        }
        
        self.price_monitor = PriceMonitor(
            exchanges=self.exchanges,
            symbols=symbols,
            update_interval=self.config.get("monitoring.update_interval_seconds", 2.0)
        )
        
        self.opportunity_finder = OpportunityFinder(
            exchanges=self.exchanges,
            min_profit_threshold=self.config.get("arbitrage.min_profit_threshold", 0.0035),
            usd_try_rate=1.0
        )
        
        self.executor = TradeExecutor(
            exchanges=self.exchanges,
            test_mode=self.config.get("test_mode", True),
            trade_amount_usd=self.config.get("arbitrage.trade_amount_try", 1000),
            cooldown_seconds=self.config.get("risk.cooldown_after_trade_seconds", 5)
        )
        
        tg_config = self.config.get("notifications.telegram", {})
        if tg_config.get("enabled", True):
            self.telegram = TelegramNotifier(
                bot_token=Config.get_env("TELEGRAM_BOT_TOKEN", "") or "",
                chat_id=Config.get_env("TELEGRAM_CHAT_ID", "") or "",
                enabled=True,
                min_profit_for_notification=tg_config.get("min_profit_for_notification", 0.005)
            )
            
    async def _check_opportunities(self) -> None:
        if not self.price_monitor or not self.opportunity_finder:
            return
            
        prices = self.price_monitor.get_all_prices()
        
        if not prices:
            return
            
        opportunities = await self.opportunity_finder.find_all_opportunities(prices)
        self._opportunities_checked += 1
        
        for opp in opportunities:
            if self.config.get("arbitrage.require_balance_check", True):
                coin = opp.buy_symbol.split("/")[0]
                imbalance = self._check_imbalance(coin)
                max_imbalance = self.config.get("arbitrage.max_imbalance_percent", 0.20)
                
                if imbalance and imbalance > max_imbalance:
                    now = datetime.now()
                    if not self._last_imbalance_warning or (now - self._last_imbalance_warning).seconds > 300:
                        self.logger.warning(f"Balance imbalance for {coin}: {imbalance*100:.1f}%")
                        if self.telegram:
                            await self.telegram.send_error(
                                f"Bakiye dengesizliği: {coin} - %{imbalance*100:.1f}\n"
                                f"Manuel rebalance gerekebilir."
                            )
                        self._last_imbalance_warning = now
                    continue
            
            self.logger.info(f"Found opportunity: {opp}")
            
            if self.telegram and self.config.get("notifications.telegram.notify_on_opportunity", True):
                await self.telegram.send_opportunity(opp)
                
            if self.executor and opp.profit_after_fees >= self.config.get("arbitrage.min_profit_threshold", 0.0035):
                result = await self.executor.execute(opp)
                
                if self.telegram and self.config.get("notifications.telegram.notify_on_trade", True):
                    await self.telegram.send_trade_result(result)
                    
    async def _monitoring_loop(self) -> None:
        check_interval = self.config.get("monitoring.update_interval_seconds", 2.0)
        
        while self._running:
            try:
                await self._check_opportunities()
                await asyncio.sleep(check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Monitoring loop error: {e}")
                await asyncio.sleep(5)
                
    async def start(self) -> None:
        self.logger.info("Starting TradeBot (Binance TR <-> BtcTurk)...")
        
        if not await self._setup_exchanges():
            self.logger.error("Failed to setup exchanges. Exiting.")
            return
            
        await self._fetch_balances()
        self._setup_components()
        
        if self.telegram:
            await self.telegram.send_startup()
            
        self._running = True
        
        if self.price_monitor:
            await self.price_monitor.start()
        
        self.logger.info("TradeBot started. Monitoring for opportunities...")
        
        await self._monitoring_loop()
        
    async def stop(self) -> None:
        self.logger.info("Stopping TradeBot...")
        self._running = False
        
        if self.price_monitor:
            await self.price_monitor.stop()
            
        if self.telegram:
            stats = self.executor.get_daily_stats() if self.executor else {}
            if stats:
                await self.telegram.send_daily_summary(stats)
            await self.telegram.send_shutdown()
            await self.telegram.close()
            
        for name, exchange in self.exchanges.items():
            await exchange.disconnect()
            self.logger.info(f"{name} disconnected")
            
        self.logger.info(f"TradeBot stopped. Opportunities checked: {self._opportunities_checked}")


async def main():
    bot = TradeBot()
    
    def signal_handler(sig, frame):
        print("\nShutdown signal received...")
        asyncio.create_task(bot.stop())
        
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        await bot.start()
    except KeyboardInterrupt:
        await bot.stop()
    except Exception as e:
        print(f"Fatal error: {e}")
        await bot.stop()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
