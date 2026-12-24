from aiogram.fsm.state import State, StatesGroup


class SearchStates(StatesGroup):
    waiting_query = State()
    waiting_url = State()


class FilterStates(StatesGroup):
    waiting_custom_price = State()
    waiting_promo = State()


class SupportStates(StatesGroup):
    waiting_message = State()


class CityStates(StatesGroup):
    waiting_custom_city = State()
