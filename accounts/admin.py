from django.contrib import admin

from accounts.models import Role, User, Verification


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """Admin registration for the custom User model."""

    list_display = ("email", "first_name", "last_name", "phone_number", "national_id", "user_type", "is_staff", "is_active", "created_at")
    search_fields = ("email", "first_name", "last_name", "phone_number")
    list_filter = ("is_staff", "is_active", "is_superuser", "created_at")
    ordering = ("-created_at",)


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    """Admin registration for Role."""

    list_display = ("name", "description", "created_at")
    search_fields = ("name",)


@admin.register(Verification)
class VerificationAdmin(admin.ModelAdmin):
    """Admin registration for Verification codes."""

    list_display = ("user", "code", "is_verified", "expires_at", "created_at")
    search_fields = ("user__email", "code")
    list_filter = ("is_verified",)
