import ccxt.async_support as ccxt
from typing import Optional, Union, List
from .base import BaseExchange, Ticker, OrderBook, Balance, Order, OrderSide, OrderType


class BinanceTRExchange(BaseExchange):
    def __init__(self, api_key: str, api_secret: str, testnet: bool = False, fees: dict = None):
        super().__init__(api_key, api_secret, testnet)
        self.client: Optional[ccxt.binance] = None
        self.fees = fees or {"maker": 0.001, "taker": 0.001}
        
    async def connect(self) -> bool:
        try:
            self.client = ccxt.binance({
                "apiKey": self.api_key,
                "secret": self.api_secret,
                "enableRateLimit": True,
                "options": {
                    "defaultType": "spot",
                },
                "urls": {
                    "api": {
                        "public": "https://api.binance.tr/api/v3",
                        "private": "https://api.binance.tr/api/v3",
                    }
                }
            })
            
            await self.client.load_markets()
            return True
        except Exception as e:
            print(f"Binance TR connection error: {e}")
            return False
    
    async def disconnect(self) -> None:
        if self.client:
            await self.client.close()
            
    async def get_ticker(self, symbol: str) -> Optional[Ticker]:
        try:
            ticker = await self.client.fetch_ticker(symbol)
            return Ticker(
                symbol=symbol,
                bid=float(ticker["bid"]),
                ask=float(ticker["ask"]),
                last=float(ticker["last"]),
                timestamp=ticker["timestamp"] / 1000,
                exchange="binancetr"
            )
        except Exception as e:
            print(f"Binance TR get_ticker error: {e}")
            return None
            
    async def get_orderbook(self, symbol: str, limit: int = 20) -> Optional[OrderBook]:
        try:
            ob = await self.client.fetch_order_book(symbol, limit)
            return OrderBook(
                symbol=symbol,
                bids=[(float(b[0]), float(b[1])) for b in ob["bids"]],
                asks=[(float(a[0]), float(a[1])) for a in ob["asks"]],
                timestamp=ob["timestamp"] / 1000,
                exchange="binancetr"
            )
        except Exception as e:
            print(f"Binance TR get_orderbook error: {e}")
            return None
            
    async def get_balance(self, currency: Optional[str] = None) -> Union[List[Balance], Balance, None]:
        try:
            balances = await self.client.fetch_balance()
            result = []
            
            for curr, data in balances.items():
                if curr in ["info", "timestamp", "datetime", "free", "used", "total"]:
                    continue
                    
                balance = Balance(
                    currency=curr,
                    free=float(data.get("free", 0)),
                    used=float(data.get("used", 0)),
                    total=float(data.get("total", 0))
                )
                
                if currency and curr == currency:
                    return balance
                    
                if balance.total > 0:
                    result.append(balance)
                    
            return result if not currency else None
        except Exception as e:
            print(f"Binance TR get_balance error: {e}")
            return [] if not currency else None
            
    async def create_order(
        self,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        amount: float,
        price: Optional[float] = None
    ) -> Optional[Order]:
        try:
            order = await self.client.create_order(
                symbol=symbol,
                type=order_type.value,
                side=side.value,
                amount=amount,
                price=price
            )
            
            return Order(
                id=order["id"],
                symbol=symbol,
                side=side,
                type=order_type,
                price=float(order.get("price", 0) or 0),
                amount=float(order["amount"]),
                filled=float(order.get("filled", 0) or 0),
                remaining=float(order.get("remaining", 0) or 0),
                status=order["status"],
                timestamp=order["timestamp"] / 1000
            )
        except Exception as e:
            print(f"Binance TR create_order error: {e}")
            return None
            
    async def cancel_order(self, order_id: str, symbol: str) -> bool:
        try:
            await self.client.cancel_order(order_id, symbol)
            return True
        except Exception as e:
            print(f"Binance TR cancel_order error: {e}")
            return False
            
    async def get_order(self, order_id: str, symbol: str) -> Optional[Order]:
        try:
            order = await self.client.fetch_order(order_id, symbol)
            return Order(
                id=order["id"],
                symbol=symbol,
                side=OrderSide(order["side"]),
                type=OrderType(order["type"]),
                price=float(order.get("price", 0) or 0),
                amount=float(order["amount"]),
                filled=float(order.get("filled", 0) or 0),
                remaining=float(order.get("remaining", 0) or 0),
                status=order["status"],
                timestamp=order["timestamp"] / 1000
            )
        except Exception as e:
            print(f"Binance TR get_order error: {e}")
            return None
            
    def get_maker_fee(self) -> float:
        return self.fees["maker"]
        
    def get_taker_fee(self) -> float:
        return self.fees["taker"]
        
    async def get_supported_symbols(self) -> List[str]:
        if self.client and self.client.markets:
            return list(self.client.markets.keys())
        return []
