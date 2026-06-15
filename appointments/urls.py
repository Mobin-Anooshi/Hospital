from django.urls import path

from appointments import views

app_name = "appointments"

urlpatterns = [
    path("doctors/", views.DoctorListView.as_view(), name="doctor_list"),
    path("doctors/<uuid:pk>/", views.DoctorDetailView.as_view(), name="doctor_detail"),
    path("doctors/<uuid:dr_specialist_pk>/book/", views.BookSlotView.as_view(), name="book_slot"),
    path("patient/", views.PatientDashboardView.as_view(), name="patient_dashboard"),
    path("patient/slots/<uuid:pk>/cancel/", views.PatientCancelSlotView.as_view(), name="patient_cancel_slot"),
    path("doctor/", views.DoctorDashboardView.as_view(), name="doctor_dashboard"),
    path("doctor/timings/", views.DoctorTimingsView.as_view(), name="doctor_timings"),
    path("doctor/visit-room/", views.DoctorVisitRoomView.as_view(), name="doctor_visit_room"),
    path("doctor/timings/<uuid:pk>/delete/", views.DeleteDrTimingView.as_view(), name="delete_timing"),
    path("doctor/availability/", views.DoctorAvailabilityView.as_view(), name="doctor_availability"),
    path("doctor/secretaries/", views.DoctorSecretariesView.as_view(), name="doctor_secretaries"),
    path("doctor/slots/<uuid:pk>/cancel/", views.CancelSlotView.as_view(), name="cancel_slot"),
    path("doctor/slots/<uuid:pk>/postpone/", views.PostponeSlotView.as_view(), name="postpone_slot"),
    path("doctor/reports/", views.DoctorReportsView.as_view(), name="doctor_reports"),
    path("doctor/patient-history/", views.DoctorPatientHistoryView.as_view(), name="doctor_patient_history"),
    path("secretary/", views.SecretaryDashboardView.as_view(), name="secretary_dashboard"),
    path("secretary/doctors/<uuid:dr_specialist_pk>/book/", views.SecretaryBookSlotView.as_view(), name="secretary_book_slot"),
    path("secretary/slots/<uuid:pk>/cancel/", views.SecretaryCancelSlotView.as_view(), name="secretary_cancel_slot"),
    path("secretary/slots/<uuid:pk>/postpone/", views.SecretaryPostponeSlotView.as_view(), name="secretary_postpone_slot"),
    path("doctor/slots/<uuid:pk>/visited/", views.MarkVisitedView.as_view(), name="mark_visited"),
    path("secretary/slots/<uuid:pk>/visited/", views.SecretaryMarkVisitedView.as_view(), name="secretary_mark_visited"),
    path("patient-profile/<uuid:slot_id>/", views.PatientProfileView.as_view(), name="patient_profile"),
]
