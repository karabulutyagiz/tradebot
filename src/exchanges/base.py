from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, List, Union
from enum import Enum


class OrderSide(Enum):
    BUY = "buy"
    SELL = "sell"


class OrderType(Enum):
    MARKET = "market"
    LIMIT = "limit"


@dataclass
class Ticker:
    symbol: str
    bid: float
    ask: float
    last: float
    timestamp: float
    exchange: str
    
    @property
    def spread(self) -> float:
        return (self.ask - self.bid) / self.bid * 100


@dataclass
class Balance:
    currency: str
    free: float
    used: float
    total: float


@dataclass
class Order:
    id: str
    symbol: str
    side: OrderSide
    type: OrderType
    price: float
    amount: float
    filled: float
    remaining: float
    status: str
    timestamp: float


@dataclass
class OrderBook:
    symbol: str
    bids: List[tuple]
    asks: List[tuple]
    timestamp: float
    exchange: str


class BaseExchange(ABC):
    def __init__(self, api_key: str, api_secret: str, testnet: bool = False):
        self.api_key = api_key
        self.api_secret = api_secret
        self.testnet = testnet
        self.name = self.__class__.__name__.lower()
        
    @abstractmethod
    async def connect(self) -> bool:
        pass
    
    @abstractmethod
    async def disconnect(self) -> None:
        pass
    
    @abstractmethod
    async def get_ticker(self, symbol: str) -> Optional[Ticker]:
        pass
    
    @abstractmethod
    async def get_orderbook(self, symbol: str, limit: int = 20) -> Optional[OrderBook]:
        pass
    
    @abstractmethod
    async def get_balance(self, currency: Optional[str] = None) -> Union[List[Balance], Balance, None]:
        pass
    
    @abstractmethod
    async def create_order(
        self,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        amount: float,
        price: Optional[float] = None
    ) -> Optional[Order]:
        pass
    
    @abstractmethod
    async def cancel_order(self, order_id: str, symbol: str) -> bool:
        pass
    
    @abstractmethod
    async def get_order(self, order_id: str, symbol: str) -> Optional[Order]:
        pass
    
    @abstractmethod
    def get_maker_fee(self) -> float:
        pass
    
    @abstractmethod
    def get_taker_fee(self) -> float:
        pass
    
    @abstractmethod
    async def get_supported_symbols(self) -> List[str]:
        pass
