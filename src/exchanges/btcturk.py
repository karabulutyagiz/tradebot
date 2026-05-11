import aiohttp
import hmac
import hashlib
import time
import base64
from typing import Optional, Union, List
from .base import BaseExchange, Ticker, OrderBook, Balance, Order, OrderSide, OrderType


class BtcTurkExchange(BaseExchange):
    BASE_URL = "https://api.btcturk.com"
    
    def __init__(self, api_key: str, api_secret: str, testnet: bool = False, fees: dict = None):
        super().__init__(api_key, api_secret, testnet)
        self.session: Optional[aiohttp.ClientSession] = None
        self.fees = fees or {"maker": 0.0009, "taker": 0.0019}
        self._markets: dict = {}
        
    async def connect(self) -> bool:
        try:
            self.session = aiohttp.ClientSession()
            await self._load_markets()
            return True
        except Exception as e:
            print(f"BtcTurk connection error: {e}")
            return False
            
    async def disconnect(self) -> None:
        if self.session:
            await self.session.close()
            
    async def _load_markets(self) -> None:
        try:
            async with self.session.get(f"{self.BASE_URL}/api/v2/exchangeinfo") as resp:
                data = await resp.json()
                if data.get("success"):
                    for market in data.get("data", {}).get("markets", []):
                        self._markets[market["name"]] = market
        except Exception as e:
            print(f"BtcTurk load_markets error: {e}")
            
    def _generate_signature(self, api_key: str, api_secret: str) -> tuple:
        timestamp = int(time.time() * 1000)
        message = f"{api_key}{timestamp}"
        signature = hmac.new(
            base64.b64decode(api_secret),
            message.encode(),
            hashlib.sha256
        ).digest()
        signature_b64 = base64.b64encode(signature).decode()
        return timestamp, signature_b64
        
    async def _request(self, method: str, endpoint: str, signed: bool = False, params: dict = None) -> dict:
        url = f"{self.BASE_URL}{endpoint}"
        headers = {}
        params = params or {}
        
        if signed:
            timestamp, signature = self._generate_signature(self.api_key, self.api_secret)
            headers["X-PCK"] = self.api_key
            headers["X-Stamp"] = str(timestamp)
            headers["X-Signature"] = signature
            
        try:
            if method == "GET":
                async with self.session.get(url, params=params, headers=headers) as resp:
                    return await resp.json()
            elif method == "POST":
                async with self.session.post(url, json=params, headers=headers) as resp:
                    return await resp.json()
        except Exception as e:
            print(f"BtcTurk request error: {e}")
            return {}
            
    async def get_ticker(self, symbol: str) -> Optional[Ticker]:
        try:
            pair = symbol.replace("/", "_")
            async with self.session.get(f"{self.BASE_URL}/api/v2/ticker?pair={pair}") as resp:
                data = await resp.json()
                
            if data.get("success") and data.get("data"):
                ticker = data["data"][0]
                return Ticker(
                    symbol=symbol,
                    bid=float(ticker.get("bid", 0)),
                    ask=float(ticker.get("ask", 0)),
                    last=float(ticker.get("last", 0)),
                    timestamp=time.time(),
                    exchange="btcturk"
                )
        except Exception as e:
            print(f"BtcTurk get_ticker error: {e}")
        return None
        
    async def get_orderbook(self, symbol: str, limit: int = 20) -> Optional[OrderBook]:
        try:
            pair = symbol.replace("/", "_")
            async with self.session.get(f"{self.BASE_URL}/api/v2/orderbook?pair={pair}&limit={limit}") as resp:
                data = await resp.json()
                
            if data.get("success"):
                ob = data.get("data", {})
                return OrderBook(
                    symbol=symbol,
                    bids=[(float(b[0]), float(b[1])) for b in ob.get("bids", [])[:limit]],
                    asks=[(float(a[0]), float(a[1])) for a in ob.get("asks", [])[:limit]],
                    timestamp=time.time(),
                    exchange="btcturk"
                )
        except Exception as e:
            print(f"BtcTurk get_orderbook error: {e}")
        return None
        
    async def get_balance(self, currency: Optional[str] = None) -> Union[List[Balance], Balance, None]:
        try:
            data = await self._request("GET", "/api/v1/users/balances", signed=True)
            
            if data.get("success"):
                balances = data.get("data", [])
                result = []
                
                for bal in balances:
                    balance = Balance(
                        currency=bal.get("asset", ""),
                        free=float(bal.get("free", 0)),
                        used=float(bal.get("locked", 0)),
                        total=float(bal.get("balance", 0))
                    )
                    
                    if currency and bal.get("asset", "").upper() == currency.upper():
                        return balance
                        
                    if balance.total > 0:
                        result.append(balance)
                        
                return result if not currency else None
        except Exception as e:
            print(f"BtcTurk get_balance error: {e}")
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
            pair = symbol.replace("/", "")
            params = {
                "quantity": amount,
                "price": price or 0,
                "stopPrice": 0,
                "newOrderClientId": "tradebot",
                "orderMethod": "market" if order_type == OrderType.MARKET else "limit",
                "orderType": side.value,
                "pairSymbol": pair,
            }
            
            data = await self._request("POST", "/api/v1/order", signed=True, params=params)
            
            if data.get("success"):
                order_data = data.get("data", {})
                return Order(
                    id=order_data.get("id", ""),
                    symbol=symbol,
                    side=side,
                    type=order_type,
                    price=price or 0,
                    amount=amount,
                    filled=0,
                    remaining=amount,
                    status="open",
                    timestamp=time.time()
                )
        except Exception as e:
            print(f"BtcTurk create_order error: {e}")
        return None
        
    async def cancel_order(self, order_id: str, symbol: str) -> bool:
        try:
            data = await self._request("DELETE", f"/api/v1/order?id={order_id}", signed=True)
            return data.get("success", False)
        except Exception as e:
            print(f"BtcTurk cancel_order error: {e}")
            return False
            
    async def get_order(self, order_id: str, symbol: str) -> Optional[Order]:
        try:
            data = await self._request("GET", f"/api/v1/order/detail?id={order_id}", signed=True)
            
            if data.get("success"):
                order_data = data.get("data", {})
                return Order(
                    id=order_data.get("id", ""),
                    symbol=symbol,
                    side=OrderSide(order_data.get("type", "buy")),
                    type=OrderType.MARKET if order_data.get("method") == "market" else OrderType.LIMIT,
                    price=float(order_data.get("price", 0)),
                    amount=float(order_data.get("amount", 0)),
                    filled=float(order_data.get("filledAmount", 0)),
                    remaining=float(order_data.get("remainingAmount", 0)),
                    status=order_data.get("status", "unknown"),
                    timestamp=order_data.get("date", time.time())
                )
        except Exception as e:
            print(f"BtcTurk get_order error: {e}")
        return None
        
    def get_maker_fee(self) -> float:
        return self.fees["maker"]
        
    def get_taker_fee(self) -> float:
        return self.fees["taker"]
        
    async def get_supported_symbols(self) -> List[str]:
        return list(self._markets.keys())
