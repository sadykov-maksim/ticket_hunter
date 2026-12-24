from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models import BroadcastStatus, PaymentStatus, SourceHealthStatus, SupportStatus, TrackingStatus


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    email: str
    full_name: str
    role: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    telegram_id: int
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    city: Optional[str] = None
    notifications_enabled: bool
    marketing_opt_in: bool
    is_blocked: bool
    created_at: datetime
    last_active_at: datetime
    trackings_count: int = 0
    payments_total_stars: int = 0


class UserUpdate(BaseModel):
    is_blocked: Optional[bool] = None
    notifications_enabled: Optional[bool] = None


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    base_url: str
    priority: int
    is_enabled: bool
    requires_partner_api: bool
    check_interval_seconds: int
    health_status: SourceHealthStatus
    last_checked_at: Optional[datetime] = None
    last_error: Optional[str] = None
    notes: Optional[str] = None


class SourceUpdate(BaseModel):
    is_enabled: Optional[bool] = None
    check_interval_seconds: Optional[int] = Field(default=None, ge=30, le=3600)
    priority: Optional[int] = None
    notes: Optional[str] = None


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_id: int
    source_code: Optional[str] = None
    external_id: str
    title: str
    artist_or_organizer: Optional[str] = None
    city: Optional[str] = None
    venue_name: Optional[str] = None
    image_url: Optional[str] = None
    official_url: str
    starts_at: Optional[datetime] = None
    min_price_rub: Optional[int] = None
    has_available_tickets: bool
    is_popular: bool
    last_checked_at: Optional[datetime] = None
    last_check_error: Optional[str] = None


class EventUpdate(BaseModel):
    is_popular: Optional[bool] = None
    has_available_tickets: Optional[bool] = None
    min_price_rub: Optional[int] = None


class TrackingFilterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    quantity: int
    max_price_per_ticket: Optional[int] = None
    category: Optional[str] = None
    sector: Optional[str] = None
    adjacent_only: bool


class TrackingTaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    user_telegram_id: Optional[int] = None
    event_id: int
    event_title: Optional[str] = None
    status: TrackingStatus
    price_stars_snapshot: int
    notifications_sent_count: int
    last_checked_at: Optional[datetime] = None
    last_error: Optional[str] = None
    activated_at: Optional[datetime] = None
    created_at: datetime
    filters: Optional[TrackingFilterOut] = None


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    user_telegram_id: Optional[int] = None
    tracking_task_id: int
    provider: str
    currency: str
    amount_stars: int
    rub_equivalent: int
    status: PaymentStatus
    telegram_payment_charge_id: Optional[str] = None
    paid_at: Optional[datetime] = None
    created_at: datetime


class RefundRequest(BaseModel):
    reason: str = "Невозможность оказания услуги"
    admin_note: Optional[str] = None


class TariffOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    description: str
    stars_price: int
    rub_reference_price: int
    check_interval_seconds: int
    is_active: bool
    updated_at: datetime


class TariffUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    stars_price: Optional[int] = Field(default=None, ge=1, le=100000)
    rub_reference_price: Optional[int] = Field(default=None, ge=0, le=1000000)
    check_interval_seconds: Optional[int] = Field(default=None, ge=30, le=3600)
    is_active: Optional[bool] = None


class PromoCodeCreate(BaseModel):
    code: str = Field(min_length=2, max_length=64)
    discount_percent: int = Field(ge=1, le=99)
    max_uses: Optional[int] = Field(default=None, ge=1)
    valid_until: Optional[datetime] = None


class PromoCodeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    discount_percent: int
    max_uses: Optional[int] = None
    used_count: int
    valid_until: Optional[datetime] = None
    is_active: bool
    created_at: datetime


class PromoCodeUpdate(BaseModel):
    is_active: Optional[bool] = None
    discount_percent: Optional[int] = Field(default=None, ge=1, le=99)
    max_uses: Optional[int] = Field(default=None, ge=1)


class SupportTicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    user_telegram_id: Optional[int] = None
    username: Optional[str] = None
    subject: str
    message: str
    admin_reply: Optional[str] = None
    status: SupportStatus
    created_at: datetime
    updated_at: datetime


class SupportReplyRequest(BaseModel):
    reply: str = Field(min_length=1, max_length=2000)
    status: SupportStatus = SupportStatus.CLOSED


class BroadcastCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    message: str = Field(min_length=2, max_length=4000)


class BroadcastOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    message: str
    status: BroadcastStatus
    recipients_count: int
    sent_count: int
    failed_count: int
    created_at: datetime
    sent_at: Optional[datetime] = None


class DashboardStats(BaseModel):
    total_users: int
    active_trackings: int
    total_events: int
    paid_orders: int
    refunded_orders: int
    revenue_stars: int
    revenue_rub_equivalent: int
    conversion_bot_to_check: float
    conversion_check_to_payment: float
    open_support_tickets: int
    error_trackings: int
    recent_logs: list[dict[str, Any]]


class FunnelStep(BaseModel):
    event_name: str
    label: str
    count: int


class TrafficMetric(BaseModel):
    utm_source: str
    utm_campaign: str
    users_count: int
    paid_users_count: int
    revenue_stars: int
    revenue_rub_equivalent: int
    arpu_stars: float


class AnalyticsReport(BaseModel):
    funnel: list[FunnelStep]
    traffic: list[TrafficMetric]
    summary: dict[str, Any]


class MockAvailabilityToggle(BaseModel):
    has_tickets: bool
    category: str = "Танцпол"
    price_rub: int = 4500
    quantity: int = 4
    adjacent_available: bool = False
