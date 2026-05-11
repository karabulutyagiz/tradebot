import asyncio
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
from datetime import datetime

from ..exchanges.base import BaseExchange, Ticker
from ..utils.logger import get_logger


@dataclass
class PriceUpdate:
    exchange: str
    symbol: str
    bid: float
    ask: float
    timestamp: datetime
    usd_rate: Optional[float] = None


class PriceMonitor:
    def __init__(
        self,
        exchanges: Dict[str, BaseExchange],
        symbols: Dict[str, List[str]],
        update_interval: float = 2.0
    ):
        self.exchanges = exchanges
        self.symbols = symbols
        self.update_interval = update_interval
        self.logger = get_logger("price_monitor")
        
        self._prices: Dict[str, Dict[str, Ticker]] = {}
        self._usd_try_rate: float = 34.5
        self._callbacks: List[Callable] = []
        self._running = False
        self._tasks: List[asyncio.Task] = []
        
    def add_callback(self, callback: Callable) -> None:
        self._callbacks.append(callback)
        
    def remove_callback(self, callback: Callable) -> None:
        if callback in self._callbacks:
            self._callbacks.remove(callback)
            
    async def _notify_callbacks(self, update: PriceUpdate) -> None:
        for callback in self._callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(update)
                else:
                    callback(update)
            except Exception as e:
                self.logger.error(f"Callback error: {e}")
                
    async def _fetch_usd_try_rate(self) -> float:
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "https://api.exchangerate-api.com/v4/latest/USD"
                ) as resp:
                    data = await resp.json()
                    return data.get("rates", {}).get("TRY", 34.5)
        except Exception as e:
            self.logger.warning(f"USD/TRY fetch error: {e}, using default rate")
            return self._usd_try_rate
            
    async def _monitor_exchange(self, name: str, exchange: BaseExchange) -> None:
        symbols = self.symbols.get(name, [])
        
        while self._running:
            try:
                for symbol in symbols:
                    if not self._running:
                        break
                        
                    ticker = await exchange.get_ticker(symbol)
                    if ticker:
                        if name not in self._prices:
                            self._prices[name] = {}
                        self._prices[name][symbol] = ticker
                        
                        update = PriceUpdate(
                            exchange=name,
                            symbol=symbol,
                            bid=ticker.bid,
                            ask=ticker.ask,
                            timestamp=datetime.now(),
                            usd_rate=self._usd_try_rate if "TRY" in symbol else None
                        )
                        
                        await self._notify_callbacks(update)
                        
                await asyncio.sleep(self.update_interval)
            except Exception as e:
                self.logger.error(f"Error monitoring {name}: {e}")
                await asyncio.sleep(5)
                
    async def start(self) -> None:
        self._running = True
        self._usd_try_rate = await self._fetch_usd_try_rate()
        
        self.logger.info(f"Starting price monitor. USD/TRY: {self._usd_try_rate}")
        
        for name, exchange in self.exchanges.items():
            task = asyncio.create_task(
                self._monitor_exchange(name, exchange)
            )
            self._tasks.append(task)
            
    async def stop(self) -> None:
        self._running = False
        
        for task in self._tasks:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
                
        self._tasks = []
        self.logger.info("Price monitor stopped")
        
    def get_price(self, exchange: str, symbol: str) -> Optional[Ticker]:
        return self._prices.get(exchange, {}).get(symbol)
        
    def get_all_prices(self) -> Dict[str, Dict[str, Ticker]]:
        return self._prices
        
    @property
    def usd_try_rate(self) -> float:
        return self._usd_try_rate
