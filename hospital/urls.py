from django.urls import path

from hospital import views

app_name = "hospital"

urlpatterns = [
    path("", views.HospitalListView.as_view(), name="list"),
    path("<uuid:pk>/", views.HospitalDetailView.as_view(), name="detail"),
]
