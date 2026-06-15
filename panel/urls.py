from django.urls import path

from panel import views

app_name = "panel"

urlpatterns = [
    path("", views.DashboardView.as_view(), name="dashboard"),

    # Hospitals
    path("hospitals/", views.HospitalListView.as_view(), name="hospitals"),
    path("hospitals/add/", views.HospitalCreateView.as_view(), name="hospital_add"),
    path("hospitals/<uuid:pk>/edit/", views.HospitalUpdateView.as_view(), name="hospital_edit"),
    path("hospitals/<uuid:pk>/delete/", views.HospitalDeleteView.as_view(), name="hospital_delete"),

    # Doctors
    path("doctors/", views.DoctorListView.as_view(), name="doctors"),
    path("doctors/add/", views.CreateDoctorView.as_view(), name="doctor_add"),
    path("doctors/<uuid:pk>/", views.DoctorDetailView.as_view(), name="doctor_detail"),

    # Specialists
    path("specialists/", views.SpecialistListView.as_view(), name="specialist_list"),
    path("specialists/add/", views.CreateSpecialistView.as_view(), name="specialist_add"),

    # Clinics
    path("clinics/", views.ClinicListView.as_view(), name="clinics"),
    path("clinics/add/", views.ClinicCreateView.as_view(), name="clinic_add"),
    path("clinics/<uuid:pk>/edit/", views.ClinicUpdateView.as_view(), name="clinic_edit"),

    # Slots
    path("slots/", views.SlotListView.as_view(), name="slots"),

    # Insurance types
    path("insurance/", views.InsuranceTypeListView.as_view(), name="insurance_types"),
    path("insurance/add/", views.InsuranceTypeCreateView.as_view(), name="insurance_type_add"),
    path("insurance/<uuid:pk>/edit/", views.InsuranceTypeUpdateView.as_view(), name="insurance_type_edit"),

    # Polls
    path("polls/", views.PollListView.as_view(), name="polls"),
    path("polls/add/", views.PollCreateView.as_view(), name="poll_add"),

    # HIS Sync
    path("his/", views.HisDashboardView.as_view(), name="his_dashboard"),

    # Secretaries
    path("secretaries/", views.SecretaryListView.as_view(), name="secretary_list"),
    path("secretaries/add/", views.CreateSecretaryView.as_view(), name="secretary_add"),

    # Timings
    path("timings/", views.TimingListView.as_view(), name="timings"),

    # Schedule extension
    path("run-schedule-extension/", views.RunScheduleExtensionView.as_view(), name="run_schedule_extension"),
]
