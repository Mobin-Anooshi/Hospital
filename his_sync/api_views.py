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

نام فیلدهای ورودی: سرور HIS خارجی از نام‌های PascalCase/camelCase استفاده می‌کند
(مطابق @JsonProperty در DTOهای Java). اینجا آن‌ها به snake_case مدل Django نگاشت می‌شوند.
"""
import json
import logging

from django.db import models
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


# ---------------------------------------------------------------------------
# Field-name mapping: JSON key (from HIS) → Django model field name
# ---------------------------------------------------------------------------

SERVICE_TYPES_MAP = {
    "ServiceId": "service_id",
    "ServiceCode": "service_code",
    "ServiceName": "title",
    "ServiceParentId": "service_parent",
}

PATIENT_RECEPTION_MAP = {
    "ReceptionID": "reception_id",
    "ReceptionCode": "reception_code",
    "ReceptionDate": "reception_date",
    "ReceptionTime": "reception_time",
    "NationalNo": "national_no",
}

PATIENT_GIVEN_SERVICE_MAP = {
    "ReceptionID": "_reception_id",
    "GlobalReceptionId": "global_reception_id",
    "ServiceId": "service_id",
    "ServiceName": "service_name",
    "ServiceParentId": "service_parent_id",
    "SectionId": "section_id",
    "Answer": "answer",
    "AnswerDate": "answer_date",
    "RangeId": "range_id",
    "NormalRange": "normal_range",
    "UnitName": "unit_name",
    "CalculatedFreeRate": "calculated_free_rate",
    "CalculatedInsuranceRate": "calculated_insurance_rate",
    "CalculatedServiceRate": "calculated_service_rate",
    "InsuranceName": "insurance_name",
    "InsuranceSupplementaryName": "insurance_supplementary_name",
    "PacsCode": "pacs_code",
}

PATIENT_BEDRIDDEN_MAP = {
    "NationalNumber": "national_number",
    "ID": "his_id",
    "Code": "code",
    "DocumentCode": "document_code",
    "BedCode": "bed_code",
    "ReferralDate": "referral_date",
    "ReferralCode": "referral_code",
    "ReferralTime": "referral_time",
    "DiseaseCode": "disease_code",
    "ReleaseDate": "release_date",
    "MustPay": "must_pay",
    "InsuranceShareRate": "insurance_share_rate",
    "SumFreePatientRate": "sum_free_patient_rate",
    "InsuranceSupplementaryShareRate": "insurance_supplementary_share_rate",
    "PatientShareRate": "patient_share_rate",
}

PATIENT_DRUG_MAP = {
    "DocumentID": "document_id",
    "ReferralDocumentID": "referral_document_id",
    "RootDocumentID": "root_document_id",
    "DocumentCode": "document_code",
    "InventoryID": "inventory_id",
    "DocumentAnswerDate": "document_answer_date",
    "DocumentAnswerTime": "document_answer_time",
    "ReferralCode": "referral_code",
    "InquiryCode": "inquiry_code",
    "PartName": "part_name",
    "DrugDefinitionID": "drug_definition_id",
    "InsuranceName": "insurance_name",
    "DrugCompleteName": "drug_complete_name",
    "PatientShareRate": "patient_share_rate",
    "StandardCode": "standard_code",
    "DrugAnswerQuantity": "drug_answer_quantity",
    "DrugRate": "drug_rate",
    "DrugTotalRate": "drug_total_rate",
    "DrugPatientRate": "drug_patient_rate",
    "SumInsuranceRate": "sum_insurance_rate",
    "SumPatientRate": "sum_patient_rate",
    "InventoryName": "inventory_name",
}

# PatientMarcopacsAddDto has no @JsonProperty, so Jackson uses camelCase field names
PATIENT_MARCOPACS_MAP = {
    "pacs_code": "pacs_code",
    "pacsCode": "pacs_code",
    "receptionID": "reception_id",
    "receptionId": "reception_id",
    "ReceptionID": "reception_id",
    "reception_code": "reception_code",
    "receptionCode": "reception_code",
    "ReceptionCode": "reception_code",
    "national_no": "national_no",
    "nationalNo": "national_no",
    "NationalNo": "national_no",
    "first_name": "first_name",
    "firstName": "first_name",
    "FirstName": "first_name",
    "last_name": "last_name",
    "lastName": "last_name",
    "LastName": "last_name",
    "full_name": "full_name",
    "fullName": "full_name",
    "FullName": "full_name",
    "sex": "sex",
    "Sex": "sex",
    "birth_date": "birth_date",
    "birthDate": "birth_date",
    "BirthDate": "birth_date",
    "mobile_number": "mobile_number",
    "mobileNumber": "mobile_number",
    "MobileNumber": "mobile_number",
    "reception_date": "reception_date",
    "receptionDate": "reception_date",
    "ReceptionDate": "reception_date",
    "reception_time": "reception_time",
    "receptionTime": "reception_time",
    "ReceptionTime": "reception_time",
    "patient_type": "patient_type",
    "patientType": "patient_type",
    "PatientType": "patient_type",
    "referral_code": "referral_code",
    "referralCode": "referral_code",
    "ReferralCode": "referral_code",
}


def _remap(item, mapping):
    """Remap dict keys from HIS JSON names to Django model field names.
    Keys not present in the mapping are dropped silently."""
    result = {}
    for k, v in item.items():
        if k in mapping:
            result[mapping[k]] = v
    return result


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------

@method_decorator(csrf_exempt, name='dispatch')
@method_decorator(require_api_key, name='dispatch')
class BasePushView(View):
    """
    کلاس پایه برای دریافت داده‌های HIS — هر زیرکلاس model و
    unique_field و field_map را مشخص می‌کند تا از update_or_create استفاده شود.
    """
    model = None
    unique_field = None
    field_map = {}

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
                remapped = _remap(item, self.field_map) if self.field_map else item
                obj, created = self.save_item(remapped)
                print(f"create{data}")
                if created:
                    created_count += 1
                else:
                    updated_count += 1
            except Exception as e:
                print(f"errore{data}")
                logger.error(f"Error saving item {idx} for {self.model.__name__}: {e}")
                errors.append({"index": idx, "error": str(e), "data": item})

        return JsonResponse({
            "created": created_count,
            "updated": updated_count,
            "errors": errors,
        })

    national_no_field = None  # override in subclass if the model has a national number field

    def _resolve_user(self, item):
        """Look up the Django User by national number from the item data.
        Returns the User instance or None if not found."""
        from accounts.models import User
        national_no = item.get(self.national_no_field, '') if self.national_no_field else ''
        if not national_no:
            return None
        try:
            return User.objects.filter(national_id=national_no).first()
        except Exception:
            return None

    def save_item(self, item):
        # Remove 'id' if present to avoid clobbering the PK
        defaults = {k: v for k, v in item.items() if k not in (self.unique_field, 'id')}
        lookup = {self.unique_field: item.get(self.unique_field)}
        # Convert None to "" for CharField/TextField to avoid NOT NULL violations
        for field in self.model._meta.get_fields():
            if field.name in defaults and defaults[field.name] is None:
                if isinstance(field, (models.CharField, models.TextField)):
                    defaults[field.name] = ""
        # Set user FK if we can resolve it from the national number
        user = self._resolve_user(item)
        if user:
            defaults['user'] = user
        result, created = self.model.objects.update_or_create(
            **lookup, defaults=defaults
        )
        return result, created


# ---------------------------------------------------------------------------
# PatientReception — unique_field: reception_id
#  JSON keys from HIS: ReceptionID, ReceptionCode, ReceptionDate, ReceptionTime, NationalNo
# ---------------------------------------------------------------------------

class PatientReceptionPushView(BasePushView):
    model = PatientReception
    unique_field = 'reception_id'
    field_map = PATIENT_RECEPTION_MAP
    national_no_field = 'national_no'


# ---------------------------------------------------------------------------
# PatientDrug — composite unique: referral_document_id + document_code
#  JSON keys from HIS: DocumentID, ReferralDocumentID, RootDocumentID, DocumentCode, ...
# ---------------------------------------------------------------------------

class PatientDrugPushView(BasePushView):
    model = PatientDrug
    unique_field = 'referral_document_id'
    field_map = PATIENT_DRUG_MAP

    def save_item(self, item):
        referral_doc_id = item.get('referral_document_id', '')
        doc_code = item.get('document_code', '')
        defaults = {k: v for k, v in item.items()
                    if k not in ('referral_document_id', 'document_code', 'id')}
        for field in self.model._meta.get_fields():
            if field.name in defaults and defaults[field.name] is None:
                if isinstance(field, (models.CharField, models.TextField)):
                    defaults[field.name] = ""
        obj, created = PatientDrug.objects.update_or_create(
            referral_document_id=referral_doc_id,
            document_code=doc_code,
            defaults=defaults,
        )
        return obj, created


# ---------------------------------------------------------------------------
# PatientGivenService — composite unique: reception_id + service_id
#  JSON keys from HIS: ReceptionID, NationalNo, GlobalReceptionId, ServiceId, ...
# ---------------------------------------------------------------------------

class PatientGivenServicePushView(BasePushView):
    model = PatientGivenService
    unique_field = 'service_id'
    field_map = PATIENT_GIVEN_SERVICE_MAP
    national_no_field = '_national_no'

    def save_item(self, item):
        # Strip throwaway keys that are not model fields
        raw_national_no = item.get('NationalNo', '')
        item_with_national = dict(item)
        item_with_national['_national_no'] = raw_national_no

        reception_id_val = item.get('_reception_id', '')
        service_id = item.get('service_id', '')
        defaults = {k: v for k, v in item.items()
                    if k not in ('_reception_id', 'service_id', 'id', '_national_no')}
        for field in self.model._meta.get_fields():
            if field.name in defaults and defaults[field.name] is None:
                if isinstance(field, (models.CharField, models.TextField)):
                    defaults[field.name] = ""
        # Resolve the PatientReception FK from the reception_id string
        reception_obj = None
        if reception_id_val:
            try:
                reception_obj = PatientReception.objects.filter(
                    reception_id=reception_id_val
                ).first()
            except Exception:
                pass
        if reception_obj:
            defaults['reception'] = reception_obj
        # Resolve user from national number
        user = self._resolve_user(item_with_national)
        if user:
            defaults['patient'] = user
        # Composite unique: reception + service_id
        lookup = {'service_id': service_id}
        if reception_obj:
            lookup['reception'] = reception_obj
        obj, created = PatientGivenService.objects.update_or_create(
            **lookup, defaults=defaults,
        )
        return obj, created


# ---------------------------------------------------------------------------
# PatientMarcoPacs — unique_field: reception_code
#  JSON keys: camelCase (Jackson default) — pacsCode, receptionID, receptionCode, ...
# ---------------------------------------------------------------------------

class PatientMarcoPacsPushView(BasePushView):
    model = PatientMarcoPacs
    unique_field = 'reception_code'
    field_map = PATIENT_MARCOPACS_MAP
    national_no_field = 'national_no'


# ---------------------------------------------------------------------------
# PatientBedridden — unique_field: his_id
#  JSON keys from HIS: ID, NationalNumber, Code, DocumentCode, BedCode, ...
# ---------------------------------------------------------------------------

class PatientBedriddenPushView(BasePushView):
    model = PatientBedridden
    unique_field = 'his_id'
    field_map = PATIENT_BEDRIDDEN_MAP
    national_no_field = 'national_number'


# ---------------------------------------------------------------------------
# ServiceTypes — unique_field: service_id
#  JSON keys from HIS: ServiceId, ServiceCode, ServiceName, ServiceParentId
# ---------------------------------------------------------------------------

class ServiceTypesPushView(BasePushView):
    model = ServiceTypes
    unique_field = 'service_id'
    field_map = SERVICE_TYPES_MAP
