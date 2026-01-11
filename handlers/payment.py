from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from config import config
from utils.db import db
from utils.texts import get_text
from utils.states import PaymentStates, UserStates
from services.qr import generate_qr
from services.sheets import sheets_service
import time
import asyncio
import re

router = Router()

# Pricing Constants
PRICES = {
    "1m": 25,
    "3m": 70,
    "6m": 130
}

async def start_subscription(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user = db.get_user(user_id)
    lang = user.get("language", "en")
    
    # Check if Free Trial used
    free_trial_used = user.get("free_trial_used", False)
    
    # Build Keyboard
    kb = [
        [types.KeyboardButton(text=get_text(lang, "plan_1m")), types.KeyboardButton(text=get_text(lang, "plan_3m"))],
        [types.KeyboardButton(text=get_text(lang, "plan_6m"))],
        [types.KeyboardButton(text=get_text(lang, "main_menu"))]
    ]
    if not free_trial_used:
        kb.insert(2, [types.KeyboardButton(text=get_text(lang, "plan_free"))])

    keyboard = types.ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    
    await message.answer(get_text(lang, "choose_plan"), reply_markup=keyboard)
    await state.set_state(PaymentStates.select_plan)

@router.message(PaymentStates.select_plan)
async def process_plan_selection(message: types.Message, state: FSMContext, bot):
    user_id = message.from_user.id
    user = db.get_user(user_id)
    lang = user.get("language", "en")
    text = message.text

    if text == get_text(lang, "main_menu"):
        await state.clear()
        from handlers.user.menu import show_main_menu
        await show_main_menu(message, state, user_id)
        return

    # Determine Plan
    plan = None
    amount = 0
    is_free_trial = False

    if get_text(lang, "plan_1m") in text:
        plan = "1 Month Premium"
        amount = PRICES["1m"]
    elif get_text(lang, "plan_3m") in text:
        plan = "3 Months Premium"
        amount = PRICES["3m"]
    elif get_text(lang, "plan_6m") in text:
        plan = "6 Months Premium"
        amount = PRICES["6m"]
    elif get_text(lang, "plan_free") in text:
        if user.get("free_trial_used", False):
            await message.answer(get_text(lang, "free_trial_used"))
            return
        plan = "1 Month Free Trial"
        amount = 0
        is_free_trial = True

    if not plan:
        await message.answer("Please select a valid option.")
        return

    # Store selection in state
    await state.update_data(plan=plan, amount=amount, is_free_trial=is_free_trial, timestamp=time.time())

    # Handle Free Trial
    if is_free_trial:
        # Activate immediately
        expiry = time.time() + (30 * 24 * 3600)
        user["status"] = "premium"
        user["subscription_expiry"] = expiry
        user["free_trial_used"] = True
        user["plan"] = plan
        await db.add_user(user_id, user)
        
        await message.answer(get_text(lang, "free_trial_claimed"), reply_markup=types.ReplyKeyboardRemove())
        # Log to sheets (without email for free trial or maybe ask? Let's skip email for free trial for less friction as per UX)
        # Actually, let's just log it.
        await sheets_service.append_user([str(user_id), user.get("first_name"), user.get("username"), plan, "Active", time.strftime('%Y-%m-%d %H:%M:%S'), "Free Trial (No Email)"])
        
        await state.clear()
        from handlers.user.menu import show_main_menu
        await show_main_menu(message, state, user_id)
        return

    # Handle Paid Plan
    # Generate QR
    qr_image = await generate_qr(amount, note=f"Plan: {plan}")
    
    # Send QR
    await message.answer_photo(
        photo=types.BufferedInputFile(qr_image.read(), filename="qr.png"),
        caption=get_text(lang, "pay_prompt", amount=amount),
        reply_markup=types.ReplyKeyboardRemove()
    )
    
    await state.set_state(PaymentStates.upload_screenshot)
    
    # Start Timer Task (Fire and forget, but ideally needed cancellation logic if user uploads)
    # For simplicity, we just rely on timestamp check if we were enforcing strict timer, 
    # but to auto-cancel we need a background task. 
    # Here we will just let the user know. 
    # Proper timer logic would require task storage. 
    # We will implement a "lazy" timer: checks time on upload.

@router.message(PaymentStates.upload_screenshot, F.photo)
async def process_screenshot(message: types.Message, state: FSMContext, bot):
    user_id = message.from_user.id
    user = db.get_user(user_id)
    lang = user.get("language", "en")
    
    data = await state.get_data()
    start_time = data.get("timestamp", 0)
    
    # Check 5 min timer
    if time.time() - start_time > 300: # 5 mins
        await message.answer(get_text(lang, "pay_timer_expired"))
        await state.clear()
        from handlers.user.menu import show_main_menu
        await show_main_menu(message, state, user_id)
        return

    # Forward to Admins
    for admin_id in config.ADMIN_IDS:
        try:
            # Create Approval Keyboard
            kb = types.InlineKeyboardMarkup(inline_keyboard=[
                [
                    types.InlineKeyboardButton(text="✅ Approve", callback_data=f"pay_approve_{user_id}"),
                    types.InlineKeyboardButton(text="❌ Reject", callback_data=f"pay_reject_{user_id}")
                ]
            ])
            
            caption = (
                f"💰 <b>New Payment Verification</b>\n"
                f"User: {message.from_user.full_name} (@{message.from_user.username})\n"
                f"ID: {user_id}\n"
                f"Plan: {data.get('plan')}\n"
                f"Amount: ₹{data.get('amount')}"
            )
            
            await bot.send_photo(chat_id=admin_id, photo=message.photo[-1].file_id, caption=caption, reply_markup=kb)
        except Exception as e:
            print(f"Failed to send to admin {admin_id}: {e}")

    await message.answer(get_text(lang, "waiting_approval"))
    await state.set_state(PaymentStates.waiting_approval)
    # Keep state data (plan, amount)

@router.message(PaymentStates.waiting_approval, F.text)
async def process_email_input(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user = db.get_user(user_id)
    lang = user.get("language", "en")
    text = message.text.strip()
    
    # Simple Email Regex
    if not re.match(r"[^@]+@[^@]+\.[^@]+", text):
        await message.answer(get_text(lang, "invalid_email"))
        return

    # Valid Email -> Activate
    data = await state.get_data()
    plan = data.get("plan", "Premium")
    
    # Calculate duration
    duration_days = 30
    if "3 Months" in plan: duration_days = 90
    if "6 Months" in plan: duration_days = 180
    
    expiry = time.time() + (duration_days * 24 * 3600)
    
    user["status"] = "premium"
    user["subscription_expiry"] = expiry
    user["plan"] = plan
    user["email"] = text
    await db.add_user(user_id, user)
    
    # Save to Sheets
    await sheets_service.append_user([
        str(user_id), 
        user.get("first_name", ""), 
        user.get("username", ""), 
        plan, 
        "Active", 
        time.strftime('%Y-%m-%d %H:%M:%S'), 
        text
    ])
    
    await message.answer(get_text(lang, "premium_activated"))
    
    await state.clear()
    from handlers.user.menu import show_main_menu
    await show_main_menu(message, state, user_id)

