"""
احراز هویت ساده برای API دریافت داده از سرور HIS
Simple API key authentication for incoming HIS data push endpoints.
"""
from functools import wraps
from django.conf import settings
from django.http import JsonResponse


def require_api_key(view_func):
    """
    دکوریتور — بررسی هدر X-API-Key

    سرور خارجی باید این هدر را در هر درخواست ارسال کند:
        X-API-Key: <HIS_INCOMING_API_KEY از settings>

    اگر کلید نادرست یا غایب باشد، 401 برمی‌گرداند.
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        provided_key = request.headers.get('X-API-Key', '')
        expected_key = getattr(settings, 'HIS_INCOMING_API_KEY', None)

        if not expected_key:
            return JsonResponse(
                {"error": "سرور به درستی پیکربندی نشده است."},
                status=500
            )

        if not provided_key or provided_key != expected_key:
            return JsonResponse(
                {"error": "کلید API نامعتبر است."},
                status=401
            )

        return view_func(request, *args, **kwargs)
    return wrapper
