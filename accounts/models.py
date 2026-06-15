from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models

from accounts.managers import UserManager


class Role(models.Model):
    """Role assigned to a user (patient, doctor, secretary, admin, etc.)."""

    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, default="")
    users = models.ManyToManyField("User", blank=True, related_name="roles", db_table="user_roles")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "roles"
        verbose_name = "Role"
        verbose_name_plural = "Roles"

    def __str__(self):
        return self.name


class User(AbstractBaseUser, PermissionsMixin):
    """Custom user model keyed by email instead of username."""

    class Gender(models.TextChoices):
        MALE = "MALE", "Male"
        FEMALE = "FEMALE", "Female"
        OTHER = "OTHER", "Other"

    class UserType(models.TextChoices):
        NORMAL = "NORMAL", "Normal"
        VIP = "VIP", "Vip"
        EMERGENCY = "EMERGENCY", "Emergency"

    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=20, blank=True, default="")
    first_name = models.CharField(max_length=150, blank=True, default="")
    last_name = models.CharField(max_length=150, blank=True, default="")
    national_id = models.CharField(max_length=20, blank=True, default="")
    gender = models.CharField(
        max_length=10,
        choices=Gender.choices,
        blank=True,
        default="",
    )
    profile_image_url = models.URLField(max_length=500, blank=True, default="")
    user_type = models.CharField(
        max_length=15,
        choices=UserType.choices,
        default=UserType.NORMAL,
    )
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "users"
        verbose_name = "User"
        verbose_name_plural = "Users"

    def __str__(self):
        return self.email


class Verification(models.Model):
    """OTP / verification code sent via email, SMS, or phone."""

    class VerificationType(models.TextChoices):
        EMAIL = "EMAIL", "Email"
        SMS = "SMS", "Sms"
        PHONE = "PHONE", "Phone"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="verifications")
    code = models.CharField(max_length=6)
    is_verified = models.BooleanField(default=False)
    verification_type = models.CharField(
        max_length=10,
        choices=VerificationType.choices,
        default=VerificationType.EMAIL,
    )
    extra_data = models.JSONField(default=dict, blank=True)
    # Code expires at this time; the caller is responsible for setting it.
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "verifications"
        verbose_name = "Verification"
        verbose_name_plural = "Verifications"

    def __str__(self):
        return f"{self.user.email} - {self.code}"
