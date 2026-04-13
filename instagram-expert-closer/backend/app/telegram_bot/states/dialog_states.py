from aiogram.fsm.state import State, StatesGroup

class DialogStates(StatesGroup):
    """Состояния диалога с экспертом"""
    waiting_first_response = State()
    handling_objections = State()
    scheduling_call = State()
    waiting_payment = State()
    closed = State()

class SlotStates(StatesGroup):
    """Состояния добавления слота"""
    waiting_day = State()
    waiting_time = State()
    waiting_confirmation = State()

class PaymentStates(StatesGroup):
    """Состояния подтверждения оплаты"""
    waiting_confirmation = State()