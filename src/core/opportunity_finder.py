from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from enum import Enum

from ..exchanges.base import BaseExchange, Ticker
from ..utils.logger import get_logger


class ArbitrageType(Enum):
    CROSS_EXCHANGE = "cross_exchange"
    TRIANGULAR = "triangular"


@dataclass
class ArbitrageOpportunity:
    type: ArbitrageType
    buy_exchange: str
    sell_exchange: str
    buy_symbol: str
    sell_symbol: str
    buy_price: float
    sell_price: float
    spread_percent: float
    profit_after_fees: float
    try_amount: float
    timestamp: datetime
    
    def __str__(self) -> str:
        return (
            f"[{self.type.value.upper()}] "
            f"Buy {self.buy_symbol}@{self.buy_exchange} ({self.buy_price:,.2f} TRY) -> "
            f"Sell {self.sell_symbol}@{self.sell_exchange} ({self.sell_price:,.2f} TRY) | "
            f"Spread: {self.spread_percent * 100:.2f}% | "
            f"Net Profit: {self.profit_after_fees * 100:.2f}%"
        )


class OpportunityFinder:
    def __init__(
        self,
        exchanges: Dict[str, BaseExchange],
        min_profit_threshold: float = 0.0035,
        usd_try_rate: float = 1.0
    ):
        self.exchanges = exchanges
        self.min_profit_threshold = min_profit_threshold
        self.usd_try_rate = usd_try_rate
        self.logger = get_logger("opportunity_finder")
        
        self._symbol_pairs = {
            "BTC": "BTC/TRY",
            "ETH": "ETH/TRY",
            "SOL": "SOL/TRY",
            "XRP": "XRP/TRY",
            "DOGE": "DOGE/TRY",
        }
        
    def set_usd_try_rate(self, rate: float) -> None:
        self.usd_try_rate = rate
        
    def _calculate_profit(
        self,
        buy_price: float,
        sell_price: float,
        buy_fee: float,
        sell_fee: float
    ) -> Tuple[float, float]:
        if buy_price <= 0:
            return -1, -1
        effective_buy = buy_price * (1 + buy_fee)
        effective_sell = sell_price * (1 - sell_fee)
        profit = (effective_sell - effective_buy) / effective_buy
        spread = (sell_price - buy_price) / buy_price
        return spread, profit
        
    async def find_cross_exchange_opportunities(
        self,
        prices: Dict[str, Dict[str, Ticker]]
    ) -> List[ArbitrageOpportunity]:
        opportunities = []
        
        binancetr_prices = prices.get("binancetr", {})
        btcturk_prices = prices.get("btcturk", {})
        
        if not binancetr_prices or not btcturk_prices:
            return opportunities
            
        binancetr = self.exchanges.get("binancetr")
        btcturk = self.exchanges.get("btcturk")
        
        if not binancetr or not btcturk:
            return opportunities
            
        for base, symbol in self._symbol_pairs.items():
            binancetr_ticker = binancetr_prices.get(symbol)
            btcturk_ticker = btcturk_prices.get(symbol)
            
            if not binancetr_ticker or not btcturk_ticker:
                continue
                
            spread1, profit1 = self._calculate_profit(
                binancetr_ticker.ask,
                btcturk_ticker.bid,
                binancetr.get_taker_fee(),
                btcturk.get_taker_fee()
            )
            
            if profit1 >= self.min_profit_threshold:
                opportunities.append(ArbitrageOpportunity(
                    type=ArbitrageType.CROSS_EXCHANGE,
                    buy_exchange="binancetr",
                    sell_exchange="btcturk",
                    buy_symbol=symbol,
                    sell_symbol=symbol,
                    buy_price=binancetr_ticker.ask,
                    sell_price=btcturk_ticker.bid,
                    spread_percent=spread1,
                    profit_after_fees=profit1,
                    try_amount=1000,
                    timestamp=datetime.now()
                ))
                
            spread2, profit2 = self._calculate_profit(
                btcturk_ticker.ask,
                binancetr_ticker.bid,
                btcturk.get_taker_fee(),
                binancetr.get_taker_fee()
            )
            
            if profit2 >= self.min_profit_threshold:
                opportunities.append(ArbitrageOpportunity(
                    type=ArbitrageType.CROSS_EXCHANGE,
                    buy_exchange="btcturk",
                    sell_exchange="binancetr",
                    buy_symbol=symbol,
                    sell_symbol=symbol,
                    buy_price=btcturk_ticker.ask,
                    sell_price=binancetr_ticker.bid,
                    spread_percent=spread2,
                    profit_after_fees=profit2,
                    try_amount=1000,
                    timestamp=datetime.now()
                ))
                
        return opportunities
        
    async def find_all_opportunities(
        self,
        prices: Dict[str, Dict[str, Ticker]]
    ) -> List[ArbitrageOpportunity]:
        cross_ex = await self.find_cross_exchange_opportunities(prices)
        
        all_opportunities = cross_ex
        all_opportunities.sort(key=lambda x: x.profit_after_fees, reverse=True)
        
        return all_opportunities
