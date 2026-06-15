from django.urls import path

from his_sync import views
from his_sync import api_views

app_name = "his_sync"

urlpatterns = [
    path("bedridden/", views.PatientBedriddenListView.as_view(), name="bedridden_list"),
    path("drugs/", views.PatientDrugListView.as_view(), name="drug_list"),
    path("services/", views.PatientGivenServiceListView.as_view(), name="given_service_list"),
    path("pacs/", views.PatientMarcoPacsListView.as_view(), name="marco_pacs_list"),
    path("receptions/", views.PatientReceptionListView.as_view(), name="reception_list"),
    path("service-types/", views.ServiceTypesListView.as_view(), name="service_types_list"),
    path("sync/", views.SyncByHISView.as_view(), name="sync"),

    # Push API endpoints (external HIS server → us)
    path("api/push/reception/", api_views.PatientReceptionPushView.as_view(), name="api_push_reception"),
    path("api/push/drug/", api_views.PatientDrugPushView.as_view(), name="api_push_drug"),
    path("api/push/given-service/", api_views.PatientGivenServicePushView.as_view(), name="api_push_given_service"),
    path("api/push/marcopacs/", api_views.PatientMarcoPacsPushView.as_view(), name="api_push_marcopacs"),
    path("api/push/bedridden/", api_views.PatientBedriddenPushView.as_view(), name="api_push_bedridden"),
    path("api/push/service-types/", api_views.ServiceTypesPushView.as_view(), name="api_push_service_types"),
]
