from aiogram.fsm.state import State, StatesGroup

class UserStates(StatesGroup):
    language_select = State()
    main_menu = State()

class PaymentStates(StatesGroup):
    select_plan = State()
    upload_screenshot = State()
    waiting_approval = State()
    enter_email = State() # Logic: Admin Approved -> Bot asks Email -> User sends Email

class AdminStates(StatesGroup):
    menu_manage = State()
    broadcast = State()
    waiting_for_email_input = State() # For manual admin entry if ever needed, though mostly User side.
