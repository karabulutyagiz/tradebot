import asyncio
from typing import Dict, Optional
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from ..exchanges.base import BaseExchange, Order, OrderSide, OrderType
from ..core.opportunity_finder import ArbitrageOpportunity, ArbitrageType
from ..utils.logger import get_logger


class TradeStatus(Enum):
    PENDING = "pending"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TradeResult:
    opportunity: ArbitrageOpportunity
    status: TradeStatus
    buy_order: Optional[Order] = None
    sell_order: Optional[Order] = None
    profit_realized: float = 0.0
    error_message: Optional[str] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class TradeExecutor:
    def __init__(
        self,
        exchanges: Dict[str, BaseExchange],
        test_mode: bool = True,
        trade_amount_usd: float = 100,
        cooldown_seconds: float = 30.0
    ):
        self.exchanges = exchanges
        self.test_mode = test_mode
        self.trade_amount_usd = trade_amount_usd
        self.cooldown_seconds = cooldown_seconds
        self.logger = get_logger("trade_executor")
        
        self._last_trade_time: Optional[datetime] = None
        self._daily_trade_count = 0
        self._daily_loss = 0.0
        self._trade_history: list[TradeResult] = []
        
    def _can_trade(self) -> tuple[bool, str]:
        if self._last_trade_time:
            elapsed = (datetime.now() - self._last_trade_time).total_seconds()
            if elapsed < self.cooldown_seconds:
                return False, f"Cooldown active. {self.cooldown_seconds - elapsed:.0f}s remaining"
                
        return True, "OK"
        
    def _calculate_trade_amount(self, opportunity: ArbitrageOpportunity) -> float:
        return self.trade_amount_usd / opportunity.buy_price
        
    async def _execute_cross_exchange(
        self,
        opportunity: ArbitrageOpportunity
    ) -> TradeResult:
        buy_exchange = self.exchanges.get(opportunity.buy_exchange)
        sell_exchange = self.exchanges.get(opportunity.sell_exchange)
        
        if not buy_exchange or not sell_exchange:
            return TradeResult(
                opportunity=opportunity,
                status=TradeStatus.FAILED,
                error_message="Exchange not found"
            )
            
        amount = self._calculate_trade_amount(opportunity)
        
        if self.test_mode:
            self.logger.info(
                f"[TEST] Would execute: Buy {amount:.6f} {opportunity.buy_symbol} "
                f"on {opportunity.buy_exchange} @ {opportunity.buy_price}, "
                f"Sell on {opportunity.sell_exchange} @ {opportunity.sell_price}"
            )
            
            return TradeResult(
                opportunity=opportunity,
                status=TradeStatus.COMPLETED,
                profit_realized=opportunity.profit_after_fees * self.trade_amount_usd
            )
            
        try:
            buy_order = await buy_exchange.create_order(
                symbol=opportunity.buy_symbol,
                side=OrderSide.BUY,
                order_type=OrderType.MARKET,
                amount=amount
            )
            
            if not buy_order or buy_order.status == "failed":
                return TradeResult(
                    opportunity=opportunity,
                    status=TradeStatus.FAILED,
                    error_message="Buy order failed"
                )
                
            sell_order = await sell_exchange.create_order(
                symbol=opportunity.sell_symbol,
                side=OrderSide.SELL,
                order_type=OrderType.MARKET,
                amount=buy_order.filled
            )
            
            if not sell_order or sell_order.status == "failed":
                await buy_exchange.cancel_order(buy_order.id, opportunity.buy_symbol)
                return TradeResult(
                    opportunity=opportunity,
                    status=TradeStatus.FAILED,
                    buy_order=buy_order,
                    error_message="Sell order failed, buy order cancelled"
                )
                
            profit = opportunity.profit_after_fees * self.trade_amount_usd
            
            return TradeResult(
                opportunity=opportunity,
                status=TradeStatus.COMPLETED,
                buy_order=buy_order,
                sell_order=sell_order,
                profit_realized=profit
            )
            
        except Exception as e:
            self.logger.error(f"Trade execution error: {e}")
            return TradeResult(
                opportunity=opportunity,
                status=TradeStatus.FAILED,
                error_message=str(e)
            )
            
    async def _execute_triangular(
        self,
        opportunity: ArbitrageOpportunity
    ) -> TradeResult:
        exchange = self.exchanges.get(opportunity.buy_exchange)
        
        if not exchange:
            return TradeResult(
                opportunity=opportunity,
                status=TradeStatus.FAILED,
                error_message="Exchange not found"
            )
            
        if self.test_mode:
            self.logger.info(
                f"[TEST] Would execute triangular arbitrage: "
                f"{opportunity.buy_symbol} -> {opportunity.sell_symbol}"
            )
            
            return TradeResult(
                opportunity=opportunity,
                status=TradeStatus.COMPLETED,
                profit_realized=opportunity.profit_after_fees * self.trade_amount_usd
            )
            
        return TradeResult(
            opportunity=opportunity,
            status=TradeStatus.FAILED,
            error_message="Triangular arbitrage not implemented for live trading"
        )
        
    async def execute(self, opportunity: ArbitrageOpportunity) -> TradeResult:
        can_trade, reason = self._can_trade()
        
        if not can_trade:
            return TradeResult(
                opportunity=opportunity,
                status=TradeStatus.CANCELLED,
                error_message=reason
            )
            
        self.logger.info(f"Executing: {opportunity}")
        
        if opportunity.type == ArbitrageType.CROSS_EXCHANGE:
            result = await self._execute_cross_exchange(opportunity)
        else:
            result = await self._execute_triangular(opportunity)
            
        self._last_trade_time = datetime.now()
        
        if result.status == TradeStatus.COMPLETED:
            self._daily_trade_count += 1
            if result.profit_realized < 0:
                self._daily_loss += abs(result.profit_realized)
                
        self._trade_history.append(result)
        
        return result
        
    def get_trade_history(self) -> list[TradeResult]:
        return self._trade_history
        
    def get_daily_stats(self) -> dict:
        completed = [t for t in self._trade_history if t.status == TradeStatus.COMPLETED]
        total_profit = sum(t.profit_realized for t in completed)
        
        return {
            "trades": self._daily_trade_count,
            "profit": total_profit,
            "loss": self._daily_loss
        }
        
    def reset_daily_stats(self) -> None:
        self._daily_trade_count = 0
        self._daily_loss = 0.0
