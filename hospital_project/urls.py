from django.contrib import admin
from django.urls import path, include

from accounts.views import LandingView

urlpatterns = [
    path("", LandingView.as_view(), name="landing"),
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("hospital/", include("hospital.urls")),
    path("appointments/", include("appointments.urls")),
    path("insurance/", include("insurance.urls")),
    path("wallet/", include("wallet.urls")),
    path("his-sync/", include("his_sync.urls")),
    path("panel/", include("panel.urls")),
]
