from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from utils.db import db
from utils.texts import get_text
import time

router = Router()

async def show_main_menu(message: types.Message, state: FSMContext, user_id: int):
    user = db.get_user(user_id)
    lang = user.get("language", "en") if user else "en"
    
    # Static buttons
    buttons = [
        [types.KeyboardButton(text=get_text(lang, "subscribe")), types.KeyboardButton(text=get_text(lang, "my_account"))],
        [types.KeyboardButton(text=get_text(lang, "support"))]
    ]

    # Dynamic buttons from DB (Admin added menus)
    menus = db.get_menus()
    for menu_name in menus:
        buttons.append([types.KeyboardButton(text=menu_name)])

    keyboard = types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
    await message.answer(get_text(lang, "main_menu"), reply_markup=keyboard)

@router.message(F.text)
async def menu_handler(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user = db.get_user(user_id)
    lang = user.get("language", "en") if user else "en"
    text = message.text

    # Route to Payment
    if text == get_text(lang, "subscribe"):
        from handlers.payment import start_subscription
        await start_subscription(message, state)
        return

    # Route to Account
    if text == get_text(lang, "my_account"):
        status = user.get("status", "free")
        expiry = user.get("subscription_expiry", 0)
        
        status_text = "Premium" if status == "premium" and expiry > time.time() else "Free"
        expiry_text = time.strftime('%Y-%m-%d', time.localtime(expiry)) if expiry > 0 else "N/A"
        
        await message.answer(f"User ID: {user_id}\nName: {user.get('first_name')}\nStatus: {status_text}\nExpiry: {expiry_text}")
        return

    # Route to Support
    if text == get_text(lang, "support"):
        await message.answer(get_text(lang, "support_link"))
        return

    # Check Dynamic Menus
    menus = db.get_menus()
    if text in menus:
        # Show dynamic menu content
        content = menus[text]
        # Check if content has 'file_id' or just text
        # For simplicity, sending text description currently.
        await message.answer(f"Menu: {text}\n{content}")
        return
    
    # If not handled, maybe it's a command or unrecognized
    # We could ignore or send a 'not recognized' ONLY if looking for menu items
    # But letting it pass for other handlers is safer.
