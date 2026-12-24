from __future__ import annotations

from typing import Optional

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from app.config import settings
from app.models import Event, TrackingStatus

TOP_CITIES: list[str] = [
    "Москва",
    "Санкт-Петербург",
    "Екатеринбург",
    "Казань",
    "Новосибирск",
]


def back_to_menu_button() -> InlineKeyboardButton:
    return InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu_main")


def back_to_menu_keyboard() -> InlineKeyboardMarkup | None:
    if settings.WEBAPP_URL and settings.WEBAPP_URL.startswith("https://"):
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="🚀 Открыть Mini App",
                        web_app=WebAppInfo(url=settings.WEBAPP_URL),
                    )
                ]
            ]
        )
    return None


def cancel_to_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="↩️ Отмена / Главное меню", callback_data="menu_main")]]
    )


def city_select_keyboard(current_city: Optional[str] = None, show_menu_btn: bool = False) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    pair: list[InlineKeyboardButton] = []
    for idx, city in enumerate(TOP_CITIES):
        prefix = "✅ " if current_city == city else "📍 "
        pair.append(InlineKeyboardButton(text=f"{prefix}{city}", callback_data=f"set_city:{idx}"))
        if len(pair) == 2:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)

    all_prefix = "✅ " if current_city is None else "🌍 "
    rows.append(
        [
            InlineKeyboardButton(text=f"{all_prefix}Все города", callback_data="set_city:all"),
            InlineKeyboardButton(text="✏️ Другой город", callback_data="set_city:custom"),
        ]
    )
    if show_menu_btn:
        rows.append([back_to_menu_button()])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def main_menu_keyboard(city: Optional[str] = None) -> InlineKeyboardMarkup:
    city_label = f"📍 Город: {city}" if city else "🌍 Город: Все города"
    rows: list[list[InlineKeyboardButton]] = []
    if settings.WEBAPP_URL and settings.WEBAPP_URL.startswith("https://"):
        rows.append(
            [
                InlineKeyboardButton(
                    text="🚀 Открыть TICKET HUNTER",
                    web_app=WebAppInfo(url=settings.WEBAPP_URL),
                )
            ]
        )
    rows.extend(
        [
            [
                InlineKeyboardButton(text="🔍 Найти мероприятие", callback_data="menu_search"),
                InlineKeyboardButton(text="🔗 Проверить по ссылке", callback_data="menu_check_url"),
            ],
            [
                InlineKeyboardButton(text="🎫 Мои отслеживания", callback_data="cab_trackings"),
                InlineKeyboardButton(text="🔥 Популярные", callback_data="show_popular"),
            ],
            [
                InlineKeyboardButton(text="👤 Личный кабинет", callback_data="menu_cabinet"),
                InlineKeyboardButton(text="💬 Поддержка", callback_data="menu_support"),
            ],
            [
                InlineKeyboardButton(text=city_label, callback_data="open_city_select"),
            ],
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def event_card_keyboard(event: Event) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    if event.has_available_tickets:
        rows.append([InlineKeyboardButton(text="🎟 Перейти к покупке", url=event.official_url)])
        rows.append([InlineKeyboardButton(text="🔔 Отслеживать снижение / другие места", callback_data=f"setup_track:{event.id}")])
    else:
        rows.append([InlineKeyboardButton(text="🔔 Отслеживать билеты", callback_data=f"setup_track:{event.id}")])

    rows.append([InlineKeyboardButton(text="🔄 Проверить повторно", callback_data=f"recheck:{event.id}")])
    rows.append(
        [
            InlineKeyboardButton(text="🔍 Другой поиск", callback_data="menu_search"),
            back_to_menu_button(),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def filter_config_keyboard(
    event_id: int,
    quantity: int,
    max_price: Optional[int],
    category: str,
    adjacent_only: bool,
    supports_categories: bool,
    supports_adjacent: bool,
    stars_price: int,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(
                text=f"{'• ' if quantity == n else ''}{n} бил.",
                callback_data=f"flt_qty:{event_id}:{n}",
            )
            for n in (1, 2, 3, 4)
        ],
        [
            InlineKeyboardButton(
                text=f"{'• ' if max_price == p else ''}{p // 1000}k" if p else f"{'• ' if max_price is None else ''}Любая цена",
                callback_data=f"flt_price:{event_id}:{p or 0}",
            )
            for p in (3000, 5000, 8000, 0)
        ],
        [InlineKeyboardButton(text="✏️ Ввести свою макс. цену", callback_data=f"flt_custom_price:{event_id}")],
    ]

    if supports_categories:
        cats = ["Любая категория", "Танцпол", "Фан-зона", "Сидячие места", "VIP"]
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{'• ' if category == c else ''}{c.replace(' категория', '')}",
                    callback_data=f"flt_cat:{event_id}:{idx}",
                )
                for idx, c in enumerate(cats[:3])
            ]
        )
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{'• ' if category == c else ''}{c}",
                    callback_data=f"flt_cat:{event_id}:{idx}",
                )
                for idx, c in enumerate(cats[3:], start=3)
            ]
        )

    if supports_adjacent:
        adj_label = "✅ Только соседние места" if adjacent_only else "⬜ Только соседние места"
        rows.append([InlineKeyboardButton(text=adj_label, callback_data=f"flt_adj:{event_id}")])

    rows.append([InlineKeyboardButton(text="🎁 Ввести промокод", callback_data=f"flt_promo:{event_id}")])
    rows.append([InlineKeyboardButton(text=f"⭐ Оплатить и запустить ({stars_price} ⭐)", callback_data=f"pay_stars:{event_id}")])
    rows.append(
        [
            InlineKeyboardButton(text="↩️ К мероприятию", callback_data=f"recheck:{event_id}"),
            back_to_menu_button(),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def tracking_item_keyboard(task_id: int, status: TrackingStatus) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    if status in (TrackingStatus.ACTIVE, TrackingStatus.TICKETS_FOUND, TrackingStatus.SOURCE_ERROR):
        rows.append(
            [
                InlineKeyboardButton(text="⏸ Пауза", callback_data=f"track_pause:{task_id}"),
                InlineKeyboardButton(text="⏹ Остановить", callback_data=f"track_stop:{task_id}"),
            ]
        )
    elif status == TrackingStatus.PAUSED:
        rows.append(
            [
                InlineKeyboardButton(text="▶️ Возобновить", callback_data=f"track_continue:{task_id}"),
                InlineKeyboardButton(text="⏹ Остановить", callback_data=f"track_stop:{task_id}"),
            ]
        )
    if settings.WEBAPP_URL and settings.WEBAPP_URL.startswith("https://"):
        rows.append(
            [
                InlineKeyboardButton(
                    text="🚀 Открыть в Mini App",
                    web_app=WebAppInfo(url=settings.WEBAPP_URL),
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cabinet_keyboard(notifications_enabled: bool, city: Optional[str] = None) -> InlineKeyboardMarkup:
    notif_text = "🔔 Уведомления: ВКЛ" if notifications_enabled else "🔕 Уведомления: ВЫКЛ"
    city_label = f"📍 Город: {city}" if city else "🌍 Город: Все города"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=city_label, callback_data="open_city_select")],
            [InlineKeyboardButton(text="🎫 Мои отслеживания", callback_data="cab_trackings")],
            [InlineKeyboardButton(text="📜 История найденных билетов", callback_data="cab_notifications")],
            [InlineKeyboardButton(text="💳 История платежей", callback_data="cab_payments")],
            [InlineKeyboardButton(text="💬 Мои обращения", callback_data="cab_support")],
            [InlineKeyboardButton(text=notif_text, callback_data="cab_toggle_notif")],
            [back_to_menu_button()],
        ]
    )
