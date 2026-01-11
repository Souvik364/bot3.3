from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from config import config
from utils.db import db
from utils.texts import get_text
from utils.states import PaymentStates, AdminStates
from services.sheets import sheets_service
import time
import re

router = Router()

# Helper to check admin
def is_admin(user_id):
    return user_id in config.ADMIN_IDS

@router.callback_query(F.data.startswith("pay_"))
async def admin_payment_action(callback: types.CallbackQuery, state: FSMContext, bot):
    if not is_admin(callback.from_user.id):
        return
    
    action, target_user_id = callback.data.split("_")[1], int(callback.data.split("_")[2])
    target_user = db.get_user(target_user_id)
    lang = target_user.get("language", "en") if target_user else "en"

    if action == "approve":
        # Notify User to provide Email
        try:
            # We need to set the USER's state to enter_email.
            # This is tricky without the user's FSMContext.
            # aiogram v3 lets us access Storage directly if we have key. 
            # Or simpler: Send message to user, and have a handler that catches ANY email-like text 
            # from user if they are in 'waiting_approval' state.
            
            # Use bot.send_message
            await bot.send_message(target_user_id, get_text(lang, "admin_approval"))
            await bot.send_message(target_user_id, get_text(lang, "email_prompt"))
            
            # Update state in DB/Memory? 
            # Since we can't easily cross-set state for another user without Storage access hacks,
            # we will rely on the fact the user is in 'PaymentStates.waiting_approval'.
            # We can have a handler for that state that transitions to email validation.
            # Wait, actually we can just use the storage from dispatcher if we had it, but passing `bot` is easier.
            
            # Let's edit the admin message
            await callback.message.edit_caption(caption=callback.message.caption + "\n\n✅ APPROVED. Waiting for user email.")
            
        except Exception as e:
            await callback.answer(f"Error contacting user: {e}")
            return

    elif action == "reject":
        try:
            await bot.send_message(target_user_id, get_text(lang, "admin_rejection"))
            await callback.message.edit_caption(caption=callback.message.caption + "\n\n❌ REJECTED.")
            
            # Ideally reset user state
            # logic to clear user state is hard without context. 
            # The user will be stuck in 'waiting_approval' until they send something or restart.
        except Exception:
            pass
    
    await callback.answer()

# Handler for User providing Email (Post-Approval)
# We catch this in the PAYMENT router usually, or here if we import properly.
# But since this is part of the Admin-triggered flow, let's put the logic here 
# OR put it back in Payment.py where the state exists. 
# Better design -> Payment.py handles the User interaction. 
# Admin.py handles the Admin interaction.
# So I will move the 'Email validation' handler to Payment.py in next step adjustment or append it here.
# Actually, let's keep Payment logic in Payment.py. 
# Only the callback is here.

@router.message(Command("admin"))
async def admin_dashboard(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    
    await message.answer("Admin Dashboard\nFor now, use manual DB edits for advanced menus.\nUse /broadcast to send messages.")

@router.message(Command("add_menu"))
async def add_menu(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    # Syntax: /add_menu name content
    try:
        parts = message.text.split(maxsplit=2)
        if len(parts) < 3:
            await message.answer("Usage: /add_menu <Name> <Content>")
            return
        
        name, content = parts[1], parts[2]
        await db.add_menu(name, content)
        await message.answer(f"Menu '{name}' added.")
    except Exception as e:
        await message.answer(f"Error: {e}")

