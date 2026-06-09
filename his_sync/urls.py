from django.urls import path

from his_sync import views

app_name = "his_sync"

urlpatterns = [
    path("bedridden/", views.PatientBedriddenListView.as_view(), name="bedridden_list"),
    path("drugs/", views.PatientDrugListView.as_view(), name="drug_list"),
    path("services/", views.PatientGivenServiceListView.as_view(), name="given_service_list"),
    path("pacs/", views.PatientMarcoPacsListView.as_view(), name="marco_pacs_list"),
    path("receptions/", views.PatientReceptionListView.as_view(), name="reception_list"),
    path("service-types/", views.ServiceTypesListView.as_view(), name="service_types_list"),
    path("sync/", views.SyncByHISView.as_view(), name="sync"),
]
