import asyncio
import logging
import sys
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from config import config
from utils.db import db

# Import routers (will be created in next steps, commenting out for now to allow partial runs if needed)
from handlers.user import start, menu
from handlers import payment, admin
from middlewares.subscription import SubscriptionMiddleware

# Setup logging
logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger(__name__)

async def health_check(request):
    return web.Response(text="OK", status=200)

async def start_health_server():
    app = web.Application()
    app.router.add_get('/', health_check)
    app.router.add_get('/health', health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', config.PORT)
    await site.start()
    logger.info(f"Health server started on port {config.PORT}")

async def main():
    # Load DB
    await db.load_data()

    # Initialize Bot and Dispatcher
    bot = Bot(token=config.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()

    # Register Routers (Placeholder)
    dp.include_router(start.router)
    dp.include_router(menu.router)
    dp.include_router(payment.router)
    dp.include_router(admin.router)
    
    dp.message.middleware(SubscriptionMiddleware())

    # Start Health Server
    await start_health_server()

    # Start Polling
    logger.info("Starting bot polling...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        if sys.platform == 'win32':
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped!")
