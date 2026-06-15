import jdatetime
from django import template
from datetime import date, datetime

register = template.Library()


def _to_fa_digits(s):
    """Convert English digits in a string to Persian digits."""
    en_digits = "0123456789"
    fa_digits = "۰۱۲۳۴۵۶۷۸۹"
    return str(s).translate(str.maketrans(en_digits, fa_digits))


@register.filter
def to_persian_digits(value):
    """
    تبدیل اعداد انگلیسی به فارسی
    Usage: {{ value|to_persian_digits }}
    '2024' → '۲۰۲۴'
    """
    if value is None:
        return ""
    return _to_fa_digits(value)


@register.filter
def time_persian(value):
    """تبدیل ساعت به فارسی با اعداد فارسی"""
    if value is None:
        return ""
    try:
        result = value.strftime("%H:%M")
        return _to_fa_digits(result)
    except Exception:
        return str(value)


@register.filter
def to_shamsi(value):
    """تبدیل تاریخ میلادی به شمسی — Usage: {{ my_date|to_shamsi }}"""
    if value is None:
        return ""
    try:
        if isinstance(value, datetime):
            jdt = jdatetime.datetime.fromgregorian(datetime=value)
            result = jdt.strftime("%Y/%m/%d %H:%M")
        elif isinstance(value, date):
            jdt = jdatetime.date.fromgregorian(date=value)
            result = jdt.strftime("%Y/%m/%d")
        else:
            result = str(value)
        return _to_fa_digits(result)
    except Exception:
        return str(value)


@register.filter
def to_shamsi_date(value):
    """فقط تاریخ بدون ساعت"""
    if value is None:
        return ""
    try:
        if isinstance(value, (datetime, date)):
            if isinstance(value, datetime):
                d = value.date()
            else:
                d = value
            jdt = jdatetime.date.fromgregorian(date=d)
            result = jdt.strftime("%Y/%m/%d")
        else:
            result = str(value)
        return _to_fa_digits(result)
    except Exception:
        return str(value)


@register.filter
def weekday_persian(value):
    """تبدیل WeekDays enum به فارسی"""
    mapping = {
        "SATURDAY": "شنبه",
        "SUNDAY": "یکشنبه",
        "MONDAY": "دوشنبه",
        "TUESDAY": "سه‌شنبه",
        "WEDNESDAY": "چهارشنبه",
        "THURSDAY": "پنجشنبه",
        "FRIDAY": "جمعه",
    }
    return mapping.get(str(value), str(value))


@register.filter
def visit_status_persian(value):
    """تبدیل VisitStatus به فارسی"""
    mapping = {
        "AVAILABLE": "خالی",
        "RESERVED": "رزرو شده",
        "WAITING_FOR_VISIT": "در انتظار ویزیت",
        "VISITED": "ویزیت شده",
        "CANCEL": "لغو شده",
        "CANCEL_BY_DOCTOR": "لغو توسط پزشک",
        "RESERVED_BY_PAY": "رزرو با پرداخت",
        "ABSENT": "غایب",
    }
    return mapping.get(str(value), str(value))


@register.filter
def get_item(dictionary, key):
    """Access dict value by key — Usage: {{ mydict|get_item:key }}"""
    if dictionary is None:
        return None
    return dictionary.get(str(key))


@register.filter
def display_name(user):
    """نمایش نام کامل یا شماره تلفن اگر نام موجود نبود"""
    if user is None:
        return ""
    full_name = (user.first_name or "").strip() + " " + (user.last_name or "").strip()
    full_name = full_name.strip()
    if full_name:
        return full_name
    return user.phone_number or user.email
