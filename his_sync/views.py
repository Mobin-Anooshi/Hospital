import json

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views.generic import ListView, View

from his_sync.models import (
    PatientBedridden,
    PatientDrug,
    PatientGivenService,
    PatientMarcoPacs,
    PatientReception,
    ServiceTypes,
)


def StaffRequiredMixin():
    """Return a mixin class that requires is_staff. Used inline below."""
    _base = LoginRequiredMixin

    class _Staff(_base):
        @method_decorator(staff_member_required)
        def dispatch(self, request, *args, **kwargs):
            return super().dispatch(request, *args, **kwargs)

    return _Staff


_Staff = StaffRequiredMixin()


class PatientBedriddenListView(_Staff, ListView):
    """Staff list view for PatientBedridden records."""

    model = PatientBedridden
    template_name = "his_sync/patient_bedridden_list.html"
    context_object_name = "records"
    paginate_by = 25

    def get_queryset(self):
        qs = PatientBedridden.objects.all().order_by("-created_at")
        national = self.request.GET.get("national_number")
        his_id = self.request.GET.get("his_id")
        if national:
            qs = qs.filter(national_number__icontains=national)
        if his_id:
            qs = qs.filter(his_id__icontains=his_id)
        return qs


class PatientDrugListView(_Staff, ListView):
    """Staff list view for PatientDrug records."""

    model = PatientDrug
    template_name = "his_sync/patient_drug_list.html"
    context_object_name = "records"
    paginate_by = 25

    def get_queryset(self):
        qs = PatientDrug.objects.all().order_by("-created_at")
        referral = self.request.GET.get("referral_code")
        drug = self.request.GET.get("drug_name")
        if referral:
            qs = qs.filter(referral_code__icontains=referral)
        if drug:
            qs = qs.filter(drug_complete_name__icontains=drug)
        return qs


class PatientGivenServiceListView(_Staff, ListView):
    """Staff list view for PatientGivenService records."""

    model = PatientGivenService
    template_name = "his_sync/patient_given_service_list.html"
    context_object_name = "records"
    paginate_by = 25

    def get_queryset(self):
        qs = PatientGivenService.objects.select_related("patient", "reception").order_by("-created_at")
        reception = self.request.GET.get("reception_id")
        service = self.request.GET.get("service_name")
        if reception:
            qs = qs.filter(reception__reception_id__icontains=reception)
        if service:
            qs = qs.filter(service_name__icontains=service)
        return qs


class PatientMarcoPacsListView(_Staff, ListView):
    """Staff list view for PatientMarcoPacs records."""

    model = PatientMarcoPacs
    template_name = "his_sync/patient_marco_pacs_list.html"
    context_object_name = "records"
    paginate_by = 25

    def get_queryset(self):
        qs = PatientMarcoPacs.objects.all().order_by("-created_at")
        national = self.request.GET.get("national_no")
        reception = self.request.GET.get("reception_code")
        if national:
            qs = qs.filter(national_no__icontains=national)
        if reception:
            qs = qs.filter(reception_code__icontains=reception)
        return qs


class PatientReceptionListView(_Staff, ListView):
    """Staff list view for PatientReception records."""

    model = PatientReception
    template_name = "his_sync/patient_reception_list.html"
    context_object_name = "records"
    paginate_by = 25

    def get_queryset(self):
        qs = PatientReception.objects.all().order_by("-created_at")
        national = self.request.GET.get("national_no")
        reception = self.request.GET.get("reception_id")
        if national:
            qs = qs.filter(national_no__icontains=national)
        if reception:
            qs = qs.filter(reception_id__icontains=reception)
        return qs


class ServiceTypesListView(_Staff, ListView):
    """Staff list view for ServiceTypes."""

    model = ServiceTypes
    template_name = "his_sync/service_types_list.html"
    context_object_name = "records"
    paginate_by = 25

    def get_queryset(self):
        qs = ServiceTypes.objects.all().order_by("-created_at")
        title = self.request.GET.get("title")
        if title:
            qs = qs.filter(title__icontains=title)
        return qs


class SyncByHISView(_Staff, View):
    """Endpoint to trigger HIS data sync.  POST JSON: {"entity":"...","data":[...]}."""

    def post(self, request, *args, **kwargs):
        try:
            payload = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON"}, status=400)

        entity = payload.get("entity")
        items = payload.get("data", [])
        created = 0

        if entity == "PatientBedridden":
            for item in items:
                PatientBedridden.objects.update_or_create(
                    his_id=item.get("ID", ""),
                    defaults={
                        "national_number": item.get("nationalNumber", ""),
                        "code": item.get("code", ""),
                        "document_code": item.get("documentCode", ""),
                        "bed_code": item.get("bedCode", ""),
                        "referral_date": item.get("referralDate", ""),
                        "referral_code": item.get("referralCode", ""),
                        "referral_time": item.get("referralTime", ""),
                        "disease_code": item.get("diseaseCode", ""),
                        "release_date": item.get("releaseDate", ""),
                        "must_pay": item.get("mustPay"),
                        "insurance_share_rate": item.get("insuranceShareRate"),
                        "sum_free_patient_rate": item.get("sumFreePatientRate"),
                        "insurance_supplementary_share_rate": item.get("insuranceSupplementaryShareRate"),
                        "patient_share_rate": item.get("patientShareRate"),
                    },
                )
                created += 1

        elif entity == "PatientDrug":
            for item in items:
                PatientDrug.objects.create(
                    document_id=item.get("documentID", ""),
                    referral_document_id=item.get("referralDocumentID", ""),
                    root_document_id=item.get("rootDocumentID", ""),
                    document_code=item.get("documentCode", ""),
                    inventory_id=item.get("inventoryID", ""),
                    document_answer_date=item.get("documentAnswerDate", ""),
                    document_answer_time=item.get("documentAnswerTime", ""),
                    referral_code=item.get("referralCode", ""),
                    inquiry_code=item.get("inquiryCode", ""),
                    part_name=item.get("partName", ""),
                    drug_definition_id=item.get("drugDefinitionID", ""),
                    insurance_name=item.get("insuranceName", ""),
                    drug_complete_name=item.get("drugCompleteName", ""),
                    patient_share_rate=item.get("patientShareRate"),
                    standard_code=item.get("standardCode", ""),
                    drug_answer_quantity=item.get("drugAnswerQuantity"),
                    drug_rate=item.get("drugRate"),
                    drug_total_rate=item.get("drugTotalRate"),
                    drug_patient_rate=item.get("drugPatientRate"),
                    sum_insurance_rate=item.get("sumInsuranceRate"),
                    sum_patient_rate=item.get("sumPatientRate"),
                    inventory_name=item.get("inventoryName", ""),
                )
                created += 1

        elif entity == "PatientGivenService":
            for item in items:
                reception_id_str = item.get("receptionID", "")
                reception_obj = None
                if reception_id_str:
                    reception_obj = PatientReception.objects.filter(
                        reception_id=reception_id_str
                    ).first()
                PatientGivenService.objects.create(
                    reception=reception_obj,
                    global_reception_id=item.get("globalReceptionId"),
                    service_id=item.get("serviceId", ""),
                    service_name=item.get("serviceName", ""),
                    service_parent_id=item.get("serviceParentId", ""),
                    section_id=item.get("sectionId", ""),
                    answer=item.get("answer", ""),
                    answer_date=item.get("answerDate", ""),
                    range_id=item.get("rangeId", ""),
                    normal_range=item.get("normalRange", ""),
                    unit_name=item.get("unitName", ""),
                    calculated_free_rate=item.get("calculatedFreeRate"),
                    calculated_insurance_rate=item.get("calculatedInsuranceRate"),
                    calculated_service_rate=item.get("calculatedServiceRate"),
                    insurance_name=item.get("insuranceName", ""),
                    insurance_supplementary_name=item.get("insuranceSupplementaryName", ""),
                    pacs_code=item.get("pacsCode", ""),
                )
                created += 1

        elif entity == "PatientMarcoPacs":
            for item in items:
                PatientMarcoPacs.objects.update_or_create(
                    reception_code=item.get("receptionCode", ""),
                    defaults={
                        "pacs_code": item.get("pacsCode", ""),
                        "reception_id": item.get("receptionID"),
                        "national_no": item.get("nationalNo", ""),
                        "first_name": item.get("firstName", ""),
                        "last_name": item.get("lastName", ""),
                        "full_name": item.get("fullName", ""),
                        "sex": item.get("sex", ""),
                        "birth_date": item.get("birthDate", ""),
                        "mobile_number": item.get("mobileNumber", ""),
                        "reception_date": item.get("receptionDate", ""),
                        "reception_time": item.get("receptionTime", ""),
                        "patient_type": item.get("patientType", ""),
                        "referral_code": item.get("referralCode", ""),
                        "pacs_url": item.get("pacsUrl", ""),
                    },
                )
                created += 1

        elif entity == "PatientReception":
            for item in items:
                PatientReception.objects.update_or_create(
                    reception_id=item.get("receptionID", ""),
                    defaults={
                        "reception_code": item.get("receptionCode"),
                        "reception_date": item.get("receptionDate", ""),
                        "reception_time": item.get("receptionTime", ""),
                        "national_no": item.get("nationalNo", ""),
                    },
                )
                created += 1

        elif entity == "ServiceTypes":
            for item in items:
                ServiceTypes.objects.update_or_create(
                    service_id=item.get("serviceId"),
                    defaults={
                        "service_code": item.get("serviceCode"),
                        "title": item.get("title", ""),
                        "service_parent": item.get("serviceParent", ""),
                    },
                )
                created += 1

        else:
            return JsonResponse({"error": f"Unknown entity: {entity}"}, status=400)

        # Update any PENDING HisSyncRequest for this national_id
        from his_sync.models import HisSyncRequest
        from django.utils import timezone
        HisSyncRequest.objects.filter(
            national_id__in=set(
                item.get("nationalNo", "") or item.get("national_number", "")
                for item in items
            ),
            status=HisSyncRequest.SyncStatus.PENDING,
        ).update(
            status=HisSyncRequest.SyncStatus.COMPLETED,
            completed_at=timezone.now(),
        )

        return JsonResponse({"status": "ok", "created": created})
