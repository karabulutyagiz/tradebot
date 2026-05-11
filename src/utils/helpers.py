import os
import yaml
from typing import Any, Dict, Optional
from dotenv import load_dotenv


class Config:
    def __init__(self, config_path: str = "config/settings.yaml"):
        load_dotenv()
        self.config_path = config_path
        self._config: Dict[str, Any] = {}
        self.load()
        
    def load(self) -> None:
        with open(self.config_path, "r", encoding="utf-8") as f:
            self._config = yaml.safe_load(f) or {}
            
    def get(self, key: str, default: Any = None) -> Any:
        keys = key.split(".")
        value = self._config
        
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
                
            if value is None:
                return default
                
        return value
        
    def __getitem__(self, key: str) -> Any:
        return self._config[key]
        
    @property
    def test_mode(self) -> bool:
        return self.get("test_mode", True)
        
    @property
    def min_profit_threshold(self) -> float:
        return self.get("arbitrage.min_profit_threshold", 0.01)
        
    @property
    def trade_amount_usd(self) -> float:
        return self.get("arbitrage.trade_amount_usd", 100)
        
    @staticmethod
    def get_env(key: str, default: Optional[str] = None) -> Optional[str]:
        return os.getenv(key, default)


def format_profit(profit: float) -> str:
    if profit >= 0:
        return f"+{profit * 100:.2f}%"
    return f"{profit * 100:.2f}%"


def format_price(price: float, decimals: int = 2) -> str:
    return f"{price:,.{decimals}f}"


def calculate_effective_price(
    price: float,
    fee: float,
    is_buy: bool = True
) -> float:
    if is_buy:
        return price * (1 + fee)
    return price * (1 - fee)


def validate_symbol_mapping(symbol: str, source_exchange: str, target_exchange: str) -> Optional[str]:
    mappings = {
        ("bybit", "paribu"): {
            "BTC/USDT": "BTC/TRY",
            "ETH/USDT": "ETH/TRY",
            "SOL/USDT": "SOL/TRY",
            "XRP/USDT": "XRP/TRY",
            "DOGE/USDT": "DOGE/TRY",
        },
        ("paribu", "bybit"): {
            "BTC/TRY": "BTC/USDT",
            "ETH/TRY": "ETH/USDT",
            "SOL/TRY": "SOL/USDT",
            "XRP/TRY": "XRP/USDT",
            "DOGE/TRY": "DOGE/USDT",
        }
    }
    
    key = (source_exchange.lower(), target_exchange.lower())
    return mappings.get(key, {}).get(symbol)
