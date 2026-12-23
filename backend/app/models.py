import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


def _uuid() -> str:
    return str(uuid.uuid4())


class AdminUser(Base):
    __tablename__ = "admin_users"
    id = Column(String, primary_key=True, default=_uuid)
    email = Column(String, unique=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    settings = relationship("AdminSettings", back_populates="admin", uselist=False, cascade="all, delete-orphan")


class AdminSettings(Base):
    __tablename__ = "admin_settings"
    id = Column(String, primary_key=True, default=_uuid)
    admin_id = Column(String, ForeignKey("admin_users.id"), nullable=False, unique=True)
    support_phone = Column(String, default="")
    booking_link = Column(String, default="")
    smtp_host = Column(String, default="")
    smtp_port = Column(Integer, default=587)
    smtp_username = Column(String, default="")
    smtp_password = Column(String, default="")
    smtp_from_email = Column(String, default="")
    smtp_use_tls = Column(Boolean, default=True)
    shared_support_email = Column(String, default="")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    admin = relationship("AdminUser", back_populates="settings")


class AdminNotification(Base):
    __tablename__ = "admin_notifications"
    id = Column(String, primary_key=True, default=_uuid)
    type = Column(String, nullable=False)  # ticket_new | ticket_reply | system
    title = Column(String, default="")
    message = Column(Text, default="")
    salon_id = Column(String, ForeignKey("salons.id", ondelete="SET NULL"), nullable=True)
    ref_id = Column(String, nullable=True)  # e.g. ticket id
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    salon = relationship("Salon")


class SupportTicket(Base):
    __tablename__ = "support_tickets"
    id = Column(String, primary_key=True, default=_uuid)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    user_id = Column(String, ForeignKey("salon_users.id"), nullable=True)
    title = Column(String, nullable=False)
    urgency = Column(String, default="normal")  # low | normal | high | critical
    description = Column(Text, default="")
    status = Column(String, default="open")  # open | in_progress | resolved | closed
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    salon = relationship("Salon")
    user = relationship("SalonUser")


class Salon(Base):
    __tablename__ = "salons"
    id = Column(String, primary_key=True, default=_uuid)
    name = Column(String, nullable=False)
    company_name = Column(String, default="")
    address = Column(Text, default="")
    city = Column(String, default="")
    postal_code = Column(String, default="")
    phone = Column(String, default="")
    website = Column(String, default="")
    currency = Column(String, default="TRY")
    vat_rate = Column(Float, default=20.0)
    contract_prefix = Column(String, default="EVT")
    contract_no = Column(Integer, default=0)
    reminder_days = Column(Integer, default=3)
    salon_count = Column(Integer, default=1)
    max_users = Column(Integer, default=5)
    subscription_start = Column(String, default="")
    subscription_end = Column(String, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    created_by_admin = Column(String, ForeignKey("admin_users.id"), nullable=True)
    # Payment info (bank details configured salon-wide; per-event toggle is on Event model)
    payment_bank_name = Column(String, default="")
    payment_iban = Column(String, default="")
    payment_account_holder = Column(String, default="")
    payment_description = Column(Text, default="")
    # SMTP / e-posta
    smtp_host = Column(String, default="")
    smtp_port = Column(Integer, default=587)
    smtp_username = Column(String, default="")
    smtp_password = Column(String, default="")
    smtp_from_email = Column(String, default="")
    smtp_use_tls = Column(Boolean, default=True)
    notification_email = Column(String, default="")

    users = relationship("SalonUser", back_populates="salon", cascade="all, delete-orphan")
    customers = relationship("Customer", back_populates="salon", cascade="all, delete-orphan")
    event_types = relationship("EventType", back_populates="salon", cascade="all, delete-orphan")
    venue_layouts = relationship("VenueLayout", back_populates="salon", cascade="all, delete-orphan")
    customer_field_defs = relationship("CustomerFieldDef", back_populates="salon", cascade="all, delete-orphan")
    portal_form_fields = relationship("PortalFormField", back_populates="salon", cascade="all, delete-orphan")
    org_type_fields = relationship("OrgTypeField", back_populates="salon", cascade="all, delete-orphan")
    expenses = relationship("Expense", back_populates="salon", cascade="all, delete-orphan")
    contract_templates = relationship("ContractTemplate", back_populates="salon", cascade="all, delete-orphan")
    event_form_field_defs = relationship("EventFormFieldDef", back_populates="salon", cascade="all, delete-orphan")


class SalonUser(Base):
    __tablename__ = "salon_users"
    id = Column(String, primary_key=True, default=_uuid)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    email = Column(String, unique=True, nullable=False)
    username = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="staff")  # owner | staff
    is_active = Column(Boolean, default=True)
    ui_mode = Column(String, default="full")   # full | sade
    created_at = Column(DateTime, default=datetime.utcnow)

    salon = relationship("Salon", back_populates="users")


class CustomerFieldDef(Base):
    __tablename__ = "customer_field_defs"
    id = Column(String, primary_key=True, default=_uuid)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    key = Column(String, nullable=False)
    label = Column(String, nullable=False)
    field_type = Column(String, default="text")  # text|number|date|textarea|select|checkbox|range
    options = Column(JSON, default=list)
    is_required = Column(Boolean, default=False)
    sort_order = Column(Integer, default=0)
    default_value = Column(String, default="")

    salon = relationship("Salon", back_populates="customer_field_defs")
    values = relationship("CustomerFieldValue", back_populates="field_def", cascade="all, delete-orphan")


class Customer(Base):
    __tablename__ = "customers"
    id = Column(String, primary_key=True, default=_uuid)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    name = Column(String, nullable=False, default="")
    phone = Column(String, default="")
    email = Column(String, default="")
    tc_no = Column(String, default="")
    address = Column(Text, default="")
    note = Column(Text, default="")
    portal_active = Column(Boolean, default=False)
    portal_token = Column(String, unique=True, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    salon = relationship("Salon", back_populates="customers")
    field_values = relationship("CustomerFieldValue", back_populates="customer", cascade="all, delete-orphan")
    events = relationship("Event", back_populates="customer")


class CustomerFieldValue(Base):
    __tablename__ = "customer_field_values"
    id = Column(String, primary_key=True, default=_uuid)
    customer_id = Column(String, ForeignKey("customers.id"), nullable=False)
    field_def_id = Column(String, ForeignKey("customer_field_defs.id"), nullable=False)
    value = Column(Text, default="")

    customer = relationship("Customer", back_populates="field_values")
    field_def = relationship("CustomerFieldDef", back_populates="values")


class EventType(Base):
    __tablename__ = "event_types"
    id = Column(String, primary_key=True, default=_uuid)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    name = Column(String, nullable=False)
    color = Column(String, default="#64748b")

    salon = relationship("Salon", back_populates="event_types")
    events = relationship("Event", back_populates="event_type", foreign_keys="Event.type_id")
    org_type_fields = relationship("OrgTypeField", back_populates="event_type", cascade="all, delete-orphan")


class OrgTypeField(Base):
    """Portal form fields per organization/event type. Defines what customers fill in for each event type."""
    __tablename__ = "org_type_fields"
    id = Column(String, primary_key=True, default=_uuid)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    event_type_id = Column(String, ForeignKey("event_types.id"), nullable=False)
    key = Column(String, nullable=False)
    label = Column(String, nullable=False)
    field_type = Column(String, default="text")  # text|number|date|textarea|select|checkbox|range
    options = Column(JSON, default=list)
    is_required = Column(Boolean, default=False)
    sort_order = Column(Integer, default=0)

    salon = relationship("Salon", back_populates="org_type_fields")
    event_type = relationship("EventType", back_populates="org_type_fields")


class Event(Base):
    __tablename__ = "events"
    id = Column(String, primary_key=True, default=_uuid)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    customer_id = Column(String, ForeignKey("customers.id"), nullable=True)
    title = Column(String, nullable=False, default="Yeni Davet")
    event_date = Column(String, nullable=False)
    contract_date = Column(String, default="")
    start_time = Column(String, default="19:00")
    end_time = Column(String, default="23:00")
    type_id = Column(String, ForeignKey("event_types.id"), nullable=True)
    reservation_status = Column(String, default="Ön Rezervasyon")
    tc_no = Column(String, default="")
    full_name = Column(String, default="")
    mobile_phone = Column(String, default="")
    phone = Column(String, default="")
    bride_groom = Column(String, default="")
    region = Column(String, default="")
    address = Column(Text, default="")
    guest_count = Column(Integer, default=0)
    total_fee = Column(Float, default=0)
    kapora_amount = Column(Float, default=0)
    kapora_paid = Column(Boolean, default=False)
    total_paid = Column(Float, default=0)
    payment_complete = Column(Boolean, default=False)
    email = Column(String, default="")
    portal_message = Column(Text, default="")
    note = Column(Text, default="")
    reminder_enabled = Column(Boolean, default=False)
    reminder_date = Column(String, default="")
    notifications_enabled = Column(Boolean, default=True)
    staff = Column(String, default="")
    layout_id = Column(String, ForeignKey("venue_layouts.id"), nullable=True)
    seating_enabled = Column(Boolean, default=False)
    # Appointment number (auto-increment per salon)
    appointment_no = Column(Integer, nullable=True)
    # Per-event payment toggle (portal shows payment section only when True)
    payment_enabled = Column(Boolean, default=False)
    # Customer payment claim (customer said they paid via portal)
    customer_payment_claimed = Column(Boolean, default=False)
    # Portal fields
    portal_token = Column(String, unique=True, nullable=True)
    portal_enabled = Column(Boolean, default=False)
    portal_title = Column(String, default="Davetiniz")
    portal_org_type_id = Column(String, ForeignKey("event_types.id"), nullable=True)
    portal_form_type_id = Column(String, nullable=True)  # references customer_form_types.id
    portal_layout_permission = Column(Boolean, default=False)
    portal_photos = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    customer = relationship("Customer", back_populates="events")
    event_type = relationship("EventType", back_populates="events", foreign_keys=[type_id])
    portal_org_type = relationship("EventType", foreign_keys=[portal_org_type_id])
    custom_fields = relationship("EventCustomField", back_populates="event", cascade="all, delete-orphan")
    guest_seatings = relationship("GuestSeating", back_populates="event", cascade="all, delete-orphan")
    layout_reservations = relationship("EventLayoutReservation", back_populates="event", cascade="all, delete-orphan")
    portal_submissions = relationship("PortalFormSubmission", back_populates="event", cascade="all, delete-orphan")
    payment_installments = relationship("PaymentInstallment", cascade="all, delete-orphan", order_by="PaymentInstallment.created_at")


class CustomerFormType(Base):
    """Customer portal form types — separate from calendar EventType (no color)."""
    __tablename__ = "customer_form_types"
    id = Column(String, primary_key=True, default=_uuid)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    name = Column(String, nullable=False)

    salon = relationship("Salon")
    fields = relationship("CustomerFormTypeField", back_populates="form_type", cascade="all, delete-orphan")


class CustomerFormTypeField(Base):
    """Fields for each customer form type (shown in portal form)."""
    __tablename__ = "customer_form_type_fields"
    id = Column(String, primary_key=True, default=_uuid)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    customer_form_type_id = Column(String, ForeignKey("customer_form_types.id"), nullable=False)
    key = Column(String, nullable=False)
    label = Column(String, nullable=False)
    field_type = Column(String, default="text")
    options = Column(JSON, default=list)
    is_required = Column(Boolean, default=False)
    sort_order = Column(Integer, default=0)

    salon = relationship("Salon")
    form_type = relationship("CustomerFormType", back_populates="fields")


class PortalFormSubmission(Base):
    """Stores customer form submissions from the portal."""
    __tablename__ = "portal_form_submissions"
    id = Column(String, primary_key=True, default=_uuid)
    event_id = Column(String, ForeignKey("events.id", ondelete="CASCADE"), nullable=False)
    submitted_at = Column(DateTime, default=datetime.utcnow)
    data = Column(JSON, default=dict)

    event = relationship("Event", back_populates="portal_submissions")


class EventLayoutReservation(Base):
    """Which venue layouts are reserved for an event (can be multiple salons)."""
    __tablename__ = "event_layout_reservations"
    id = Column(String, primary_key=True, default=_uuid)
    event_id = Column(String, ForeignKey("events.id", ondelete="CASCADE"), nullable=False)
    layout_id = Column(String, ForeignKey("venue_layouts.id"), nullable=False)

    event = relationship("Event", back_populates="layout_reservations")
    layout = relationship("VenueLayout")


class EventCustomField(Base):
    __tablename__ = "event_custom_fields"
    id = Column(String, primary_key=True, default=_uuid)
    event_id = Column(String, ForeignKey("events.id"), nullable=False)
    key = Column(String, nullable=False)
    label = Column(String, nullable=False)
    value = Column(Text, default="")
    field_type = Column(String, default="text")  # text|number|date|time|textarea|select|checkbox|range
    options = Column(JSON, default=list)
    sort_order = Column(Integer, default=0)

    event = relationship("Event", back_populates="custom_fields")


class VenueLayout(Base):
    __tablename__ = "venue_layouts"
    id = Column(String, primary_key=True, default=_uuid)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    name = Column(String, default="Ana Salon")
    canvas_width = Column(Integer, default=900)
    canvas_height = Column(Integer, default=600)
    stage = Column(JSON, default=lambda: {"x": 300, "y": 20, "width": 300, "height": 80})
    walls = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    salon = relationship("Salon", back_populates="venue_layouts")
    tables = relationship("VenueTable", back_populates="layout", cascade="all, delete-orphan", order_by="VenueTable.table_no")


class VenueTable(Base):
    __tablename__ = "venue_tables"
    id = Column(String, primary_key=True, default=_uuid)
    layout_id = Column(String, ForeignKey("venue_layouts.id"), nullable=False)
    table_no = Column(Integer, nullable=False)
    rotation = Column(Float, nullable=False, default=0, server_default="0")
    shape = Column(String, default="square")  # square | rectangle | long
    x = Column(Float, default=0)
    y = Column(Float, default=0)
    width = Column(Float, default=80)
    height = Column(Float, default=80)
    capacity = Column(Integer, default=8)
    label = Column(String, default="")

    layout = relationship("VenueLayout", back_populates="tables")
    seatings = relationship("GuestSeating", back_populates="table", cascade="all, delete-orphan")


class GuestSeating(Base):
    __tablename__ = "guest_seatings"
    id = Column(String, primary_key=True, default=_uuid)
    event_id = Column(String, ForeignKey("events.id"), nullable=False)
    table_id = Column(String, ForeignKey("venue_tables.id"), nullable=False)
    seat_no = Column(Integer, nullable=False)
    guest_name = Column(String, default="")

    event = relationship("Event", back_populates="guest_seatings")
    table = relationship("VenueTable", back_populates="seatings")


class EventFormFieldDef(Base):
    """Global event form field definitions per salon. Controls which fields appear in the event form."""
    __tablename__ = "event_form_field_defs"
    id = Column(String, primary_key=True, default=_uuid)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    key = Column(String, nullable=False)           # matches Event column (builtins) or custom key
    label = Column(String, nullable=False)
    field_type = Column(String, default="text")    # text|number|date|time|textarea|select|checkbox
    options = Column(JSON, default=list)
    placeholder_tag = Column(String, default="")   # e.g. %gelin_damat%
    is_visible = Column(Boolean, default=True)
    is_required = Column(Boolean, default=False)
    sort_order = Column(Integer, default=0)
    is_builtin = Column(Boolean, default=False)    # True = standard event field, can hide but not delete

    salon = relationship("Salon", back_populates="event_form_field_defs")


class EventTypeFieldDef(Base):
    """Per-event-type extra field definitions for the INTERNAL reservation form (not the guest portal)."""
    __tablename__ = "event_type_field_defs"
    id = Column(String, primary_key=True, default=_uuid)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    event_type_id = Column(String, ForeignKey("event_types.id"), nullable=False)
    key = Column(String, nullable=False)
    label = Column(String, nullable=False)
    field_type = Column(String, default="text")    # text|number|date|time|textarea|select|checkbox
    options = Column(JSON, default=list)
    is_required = Column(Boolean, default=False)
    sort_order = Column(Integer, default=0)


class PaymentInstallment(Base):
    """Ara ödeme log — a partial payment added to an event's total_paid."""
    __tablename__ = "payment_installments"
    id = Column(String, primary_key=True, default=_uuid)
    event_id = Column(String, ForeignKey("events.id"), nullable=False)
    amount = Column(Float, nullable=False)
    added_by_user_id = Column(String, ForeignKey("salon_users.id"), nullable=True)
    added_by_name = Column(String, default="")
    created_at = Column(DateTime, default=datetime.utcnow)


class ContractTemplate(Base):
    __tablename__ = "contract_templates"
    id = Column(String, primary_key=True, default=_uuid)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    name = Column(String, nullable=False)
    original_filename = Column(String, nullable=False)
    file_type = Column(String, nullable=False)   # docx | odt
    file_path = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    salon = relationship("Salon", back_populates="contract_templates")


class Expense(Base):
    __tablename__ = "expenses"
    id = Column(String, primary_key=True, default=_uuid)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    title = Column(String, nullable=False)
    amount = Column(Float, nullable=False, default=0)
    amount_type = Column(String, default="fixed")       # fixed | variable
    currency = Column(String, default="TRY")            # TRY | USD | EUR
    recurrence = Column(String, default="once")         # once | weekly | monthly | yearly | custom
    custom_period_days = Column(Integer, nullable=True)
    due_date = Column(String, nullable=False)
    event_id = Column(String, ForeignKey("events.id"), nullable=True)
    is_paid = Column(Boolean, default=False)
    is_approved = Column(Boolean, default=True)
    include_kdv = Column(Boolean, default=False)
    note = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    salon = relationship("Salon", back_populates="expenses")
    event = relationship("Event")


class Notification(Base):
    __tablename__ = "notifications"
    id = Column(String, primary_key=True, default=_uuid)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    event_id = Column(String, ForeignKey("events.id", ondelete="SET NULL"), nullable=True)
    type = Column(String, nullable=False)  # payment_claimed | payment_confirmed | email_sent | email_failed
    title = Column(String, default="")
    message = Column(Text, default="")
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    salon = relationship("Salon")
    event = relationship("Event")


class SalonNotificationTemplate(Base):
    __tablename__ = "salon_notification_templates"
    id = Column(String, primary_key=True, default=_uuid)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    event_type_id = Column(String, ForeignKey("event_types.id", ondelete="CASCADE"), nullable=True)
    days_before = Column(Integer, nullable=False)
    message_template = Column(Text, default="")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    salon = relationship("Salon")
    event_type = relationship("EventType")


class EventNotificationSchedule(Base):
    __tablename__ = "event_notification_schedules"
    id = Column(String, primary_key=True, default=_uuid)
    event_id = Column(String, ForeignKey("events.id", ondelete="CASCADE"), nullable=False)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    days_before = Column(Integer, nullable=False)
    message = Column(Text, default="")
    send_date = Column(String, nullable=False)
    is_sent = Column(Boolean, default=False)
    sent_at = Column(DateTime, nullable=True)

    event = relationship("Event")
    salon = relationship("Salon")


class PortalFormField(Base):
    """Global portal form fields for a salon (legacy, kept for backward compat)."""
    __tablename__ = "portal_form_fields"
    id = Column(String, primary_key=True, default=_uuid)
    salon_id = Column(String, ForeignKey("salons.id"), nullable=False)
    key = Column(String, nullable=False)
    label = Column(String, nullable=False)
    field_type = Column(String, default="text")
    options = Column(JSON, default=list)
    is_required = Column(Boolean, default=False)
    sort_order = Column(Integer, default=0)

    salon = relationship("Salon", back_populates="portal_form_fields")
