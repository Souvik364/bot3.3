from aiogram import BaseMiddleware
from typing import Callable, Dict, Any, Awaitable
from aiogram.types import Message
from utils.db import db
import time

class SubscriptionMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: Dict[str, Any]
    ) -> Any:
        user_id = event.from_user.id
        user = db.get_user(user_id)
        
        if user:
            # Check Expiry
            expiry = user.get("subscription_expiry", 0)
            status = user.get("status", "free")
            
            if status == "premium" and expiry < time.time():
                # Expired
                user["status"] = "expired"
                await db.add_user(user_id, user)
                # We could notify user here, but maybe intrusive on every message.
                # Just fail silently or let handler check status.
        
        return await handler(event, data)
