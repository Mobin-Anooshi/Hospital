from django.urls import path

from accounts import views

app_name = "accounts"

urlpatterns = [
    path("", views.AccountsHomeView.as_view(), name="home"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    # OTP Registration flow (3 steps)
    path("register/", views.RegisterPhoneView.as_view(), name="register"),
    path("register/verify/", views.RegisterVerifyView.as_view(), name="register_verify"),
    path("register/complete/", views.RegisterCompleteView.as_view(), name="register_complete"),
    # Profile
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path("profile/change-password/", views.ChangePasswordView.as_view(), name="change_password"),
    # Patient medical history
    path("history/", views.PatientHistoryView.as_view(), name="patient_history"),
]
