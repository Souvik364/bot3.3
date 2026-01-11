from aiogram import Router, F, types
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from utils.db import db
from utils.texts import get_text
from utils.states import UserStates
import time

router = Router()

@router.message(CommandStart())
async def cmd_start(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user_data = db.get_user(user_id)

    if not user_data:
        # New User
        await state.set_state(UserStates.language_select)
        await db.add_user(user_id, {
            "id": user_id,
            "first_name": message.from_user.first_name,
            "username": message.from_user.username,
            "language": "en", # default
            "status": "free",
            "subscription_expiry": 0,
            "free_trial_used": False, # Important for business logic
            "joined_at": time.time()
        })
        
        # Language Keyboard
        kb = [
            [types.KeyboardButton(text="English"), types.KeyboardButton(text="Hindi")],
            [types.KeyboardButton(text="Bengali")]
        ]
        keyboard = types.ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
        
        await message.answer("Welcome! Please select your language.\nस्वागत है! कृपया अपनी भाषा चुनें।\nস্বাগতম! দয়া করে আপনার ভাষা নির্বাচন করুন।", reply_markup=keyboard)
    else:
        # Existing User
        # Ensure free_trial_used key exists for old DB entries
        if "free_trial_used" not in user_data:
            user_data["free_trial_used"] = False
            await db.add_user(user_id, user_data)

        lang = user_data.get("language", "en")
        await message.answer(get_text(lang, "welcome"), reply_markup=types.ReplyKeyboardRemove())
        # Go to main menu
        from handlers.user.menu import show_main_menu
        await show_main_menu(message, state, user_id)

@router.message(UserStates.language_select)
async def language_handler(message: types.Message, state: FSMContext):
    text = message.text.lower()
    selected_lang = "en"
    if "hindi" in text:
        selected_lang = "hi"
    elif "bengali" in text:
        selected_lang = "bn"
    
    user_id = message.from_user.id
    user = db.get_user(user_id)
    if user:
        user["language"] = selected_lang
        await db.add_user(user_id, user)
    
    await state.clear()
    await message.answer(get_text(selected_lang, "language_set"), reply_markup=types.ReplyKeyboardRemove())
    
    # Go to Main Menu
    from handlers.user.menu import show_main_menu
    await show_main_menu(message, state, user_id)
