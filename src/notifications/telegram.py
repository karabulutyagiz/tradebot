import asyncio
from typing import Optional
from datetime import datetime

from ..utils.logger import get_logger


class TelegramNotifier:
    def __init__(
        self,
        bot_token: str,
        chat_id: str,
        enabled: bool = True,
        min_profit_for_notification: float = 0.015
    ):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.enabled = enabled
        self.min_profit_for_notification = min_profit_for_notification
        self.logger = get_logger("telegram")
        
        self._session = None
        
    async def _get_session(self):
        if self._session is None:
            import aiohttp
            self._session = aiohttp.ClientSession()
        return self._session
        
    async def close(self) -> None:
        if self._session:
            await self._session.close()
            self._session = None
            
    async def send_message(self, text: str, parse_mode: str = "HTML") -> bool:
        if not self.enabled:
            return True
            
        try:
            session = await self._get_session()
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
            
            payload = {
                "chat_id": self.chat_id,
                "text": text,
                "parse_mode": parse_mode
            }
            
            async with session.post(url, json=payload) as resp:
                if resp.status == 200:
                    return True
                else:
                    self.logger.error(f"Telegram API error: {await resp.text()}")
                    return False
                    
        except Exception as e:
            self.logger.error(f"Telegram send error: {e}")
            return False
            
    async def send_opportunity(self, opportunity) -> bool:
        if opportunity.profit_after_fees < self.min_profit_for_notification:
            return True
            
        emoji = "🔥" if opportunity.profit_after_fees > 0.03 else "💰"
        
        text = (
            f"{emoji} <b>Arbitraj Fırsatı!</b>\n\n"
            f"<b>Tip:</b> {opportunity.type.value.upper()}\n"
            f"<b>Al:</b> {opportunity.buy_symbol} @ {opportunity.buy_exchange}\n"
            f"<b>Sat:</b> {opportunity.sell_symbol} @ {opportunity.sell_exchange}\n\n"
            f"<b>Fiyatlar:</b>\n"
            f"  Alış: {opportunity.buy_price:.6f}\n"
            f"  Satış: {opportunity.sell_price:.6f}\n\n"
            f"<b>Kar:</b> {opportunity.profit_after_fees * 100:.2f}%\n"
            f"<b>Zaman:</b> {opportunity.timestamp.strftime('%H:%M:%S')}"
        )
        
        return await self.send_message(text)
        
    async def send_trade_result(self, result) -> bool:
        if result.status.value == "completed":
            emoji = "✅"
            status_text = "Başarılı"
        elif result.status.value == "failed":
            emoji = "❌"
            status_text = "Başarısız"
        else:
            emoji = "⏸️"
            status_text = "İptal"
            
        text = (
            f"{emoji} <b>İşlem Sonucu</b>\n\n"
            f"<b>Durum:</b> {status_text}\n"
            f"<b>Tip:</b> {result.opportunity.type.value.upper()}\n"
            f"<b>Kar/Zarar:</b> ${result.profit_realized:.2f}\n"
        )
        
        if result.error_message:
            text += f"<b>Hata:</b> {result.error_message}\n"
            
        text += f"<b>Zaman:</b> {result.timestamp.strftime('%H:%M:%S')}"
        
        return await self.send_message(text)
        
    async def send_error(self, error_message: str) -> bool:
        text = (
            f"🚨 <b>HATA</b>\n\n"
            f"{error_message}\n\n"
            f"<b>Zaman:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        
        return await self.send_message(text)
        
    async def send_startup(self) -> bool:
        text = (
            f"🤖 <b>TradeBot Başlatıldı</b>\n\n"
            f"Bybit <-> Paribu arbitraj botu aktif.\n"
            f"Minimum kar hedefi: %{self.min_profit_for_notification * 100:.1f}\n\n"
            f"<b>Zaman:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        
        return await self.send_message(text)
        
    async def send_shutdown(self) -> bool:
        text = (
            f"🛑 <b>TradeBot Durduruldu</b>\n\n"
            f"<b>Zaman:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        
        return await self.send_message(text)
        
    async def send_daily_summary(self, stats: dict) -> bool:
        profit_emoji = "📈" if stats["profit"] > 0 else "📉"
        
        text = (
            f"📊 <b>Günlük Özet</b>\n\n"
            f"<b>İşlem Sayısı:</b> {stats['trades']}\n"
            f"{profit_emoji} <b>Toplam Kar:</b> ${stats['profit']:.2f}\n"
            f"<b>Toplam Zarar:</b> ${stats['loss']:.2f}\n\n"
            f"<b>Zaman:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        
        return await self.send_message(text)
