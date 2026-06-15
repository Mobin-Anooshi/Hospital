"""
API دریافت داده از سرور HIS خارجی
External HIS server pushes patient records here via POST + X-API-Key header.

تمام endpointها:
- POST /his-sync/api/push/reception/      → PatientReception (bulk)
- POST /his-sync/api/push/drug/           → PatientDrug (bulk)
- POST /his-sync/api/push/given-service/  → PatientGivenService (bulk)
- POST /his-sync/api/push/marcopacs/      → PatientMarcoPacs (bulk)
- POST /his-sync/api/push/bedridden/      → PatientBedridden (bulk)
- POST /his-sync/api/push/service-types/  → ServiceTypes (bulk)

فرمت بدنه درخواست برای همه: لیستی از آبجکت‌ها (JSON array)
    [
      {"field1": "value1", "field2": "value2", ...},
      {"field1": "value1", ...}
    ]

پاسخ:
    {"created": N, "updated": M, "errors": [...]}
"""
import json
import logging
from datetime import datetime as gdatetime

import jdatetime
from django.views import View
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

from his_sync.api_auth import require_api_key
from his_sync.models import (
    PatientReception, PatientDrug, PatientGivenService,
    PatientMarcoPacs, PatientBedridden, ServiceTypes,
)

logger = logging.getLogger(__name__)


def parse_shamsi_to_gregorian(value):
    """
    تبدیل رشته تاریخ شمسی (مثلاً '1403/03/15' یا '1403/03/15 10:30:00')
    به آبجکت date یا datetime میلادی.
    اگر تبدیل ممکن نباشد، مقدار اصلی را برمی‌گرداند.
    """
    if not value or not isinstance(value, str):
        return value
    value = value.strip()
    try:
        if ' ' in value:
            date_part, time_part = value.split(' ', 1)
            y, m, d = map(int, date_part.split('/'))
            jdt = jdatetime.datetime(y, m, d)
            gdt = jdt.togregorian()
            h, mi, *s = map(int, time_part.split(':'))
            sec = s[0] if s else 0
            return gdt.replace(hour=h, minute=mi, second=sec)
        else:
            y, m, d = map(int, value.split('/'))
            jd = jdatetime.date(y, m, d)
            return jd.togregorian()
    except (ValueError, AttributeError):
        return value


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------

@method_decorator(csrf_exempt, name='dispatch')
@method_decorator(require_api_key, name='dispatch')
class BasePushView(View):
    """
    کلاس پایه برای دریافت داده‌های HIS — هر زیرکلاس model و
    unique_field را مشخص می‌کند تا از update_or_create استفاده شود.
    """
    model = None
    unique_field = None

    def post(self, request):
        try:
            data = json.loads(request.body.decode('utf-8'))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse({"error": "بدنه درخواست JSON معتبر نیست."}, status=400)

        if not isinstance(data, list):
            data = [data]

        created_count = 0
        updated_count = 0
        errors = []

        for idx, item in enumerate(data):
            try:
                obj, created = self.save_item(item)
                if created:
                    created_count += 1
                else:
                    updated_count += 1
            except Exception as e:
                logger.error(f"Error saving item {idx} for {self.model.__name__}: {e}")
                errors.append({"index": idx, "error": str(e), "data": item})

        return JsonResponse({
            "created": created_count,
            "updated": updated_count,
            "errors": errors,
        })

    def save_item(self, item):
        lookup = {self.unique_field: item.get(self.unique_field)}
        defaults = {k: v for k, v in item.items() if k != self.unique_field}
        obj, created = self.model.objects.update_or_create(
            **lookup, defaults=defaults
        )
        return obj, created


# ---------------------------------------------------------------------------
# PatientReception — unique_field: reception_id
# ---------------------------------------------------------------------------

class PatientReceptionPushView(BasePushView):
    model = PatientReception
    unique_field = 'reception_id'

    def save_item(self, item):
        defaults = {k: v for k, v in item.items() if k != 'reception_id'}
        obj, created = PatientReception.objects.update_or_create(
            reception_id=item.get('reception_id'),
            defaults=defaults,
        )
        return obj, created


# ---------------------------------------------------------------------------
# PatientDrug — no single unique field; use referral_document_id + document_code composite
# ---------------------------------------------------------------------------

class PatientDrugPushView(BasePushView):
    model = PatientDrug
    unique_field = 'referral_document_id'

    def save_item(self, item):
        referral_doc_id = item.get('referral_document_id', '')
        doc_code = item.get('document_code', '')
        defaults = {k: v for k, v in item.items()
                    if k not in ('referral_document_id', 'document_code')}
        obj, created = PatientDrug.objects.update_or_create(
            referral_document_id=referral_doc_id,
            document_code=doc_code,
            defaults=defaults,
        )
        return obj, created


# ---------------------------------------------------------------------------
# PatientGivenService — no single unique field; use reception_id + service_id composite
# ---------------------------------------------------------------------------

class PatientGivenServicePushView(BasePushView):
    model = PatientGivenService
    unique_field = 'reception_id'

    def save_item(self, item):
        reception_id = item.get('reception_id', '')
        service_id = item.get('service_id', '')
        defaults = {k: v for k, v in item.items()
                    if k not in ('reception_id', 'service_id')}
        obj, created = PatientGivenService.objects.update_or_create(
            reception_id=reception_id,
            service_id=service_id,
            defaults=defaults,
        )
        return obj, created


# ---------------------------------------------------------------------------
# PatientMarcoPacs — unique_field: reception_code
# ---------------------------------------------------------------------------

class PatientMarcoPacsPushView(BasePushView):
    model = PatientMarcoPacs
    unique_field = 'reception_code'

    def save_item(self, item):
        defaults = {k: v for k, v in item.items() if k != 'reception_code'}
        obj, created = PatientMarcoPacs.objects.update_or_create(
            reception_code=item.get('reception_code'),
            defaults=defaults,
        )
        return obj, created


# ---------------------------------------------------------------------------
# PatientBedridden — unique_field: his_id
# ---------------------------------------------------------------------------

class PatientBedriddenPushView(BasePushView):
    model = PatientBedridden
    unique_field = 'his_id'

    def save_item(self, item):
        defaults = {k: v for k, v in item.items() if k != 'his_id'}
        obj, created = PatientBedridden.objects.update_or_create(
            his_id=item.get('his_id'),
            defaults=defaults,
        )
        return obj, created


# ---------------------------------------------------------------------------
# ServiceTypes — unique_field: service_id
# ---------------------------------------------------------------------------

class ServiceTypesPushView(BasePushView):
    model = ServiceTypes
    unique_field = 'service_id'

    def save_item(self, item):
        defaults = {k: v for k, v in item.items() if k != 'service_id'}
        obj, created = ServiceTypes.objects.update_or_create(
            service_id=item.get('service_id'),
            defaults=defaults,
        )
        return obj, created

