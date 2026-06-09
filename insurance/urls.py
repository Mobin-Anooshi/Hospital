from django.urls import path

from insurance import views

app_name = "insurance"

urlpatterns = [
    path("", views.InsuranceListView.as_view(), name="list"),
    path("add/", views.AddInsuranceView.as_view(), name="add"),
]
