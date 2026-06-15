from django.contrib.auth.mixins import UserPassesTestMixin

from appointments.models import DrSecretary


class PatientRequiredMixin(UserPassesTestMixin):
    """Allow access to patients, secretaries, and anyone whose only role is not 'doctor'."""

    def test_func(self):
        u = self.request.user
        if not u.is_authenticated:
            return False
        if u.is_staff:
            return True
        roles = set(u.roles.values_list('name', flat=True))
        # Block only pure doctors (not secretaries, not patients, not mixed)
        if roles == {'doctor'}:
            return False
        # Allow: no roles, patient role, secretary role, mixed roles
        return True


class DoctorRequiredMixin(UserPassesTestMixin):
    """Allow access only to users with the 'doctor' role (or staff)."""

    def test_func(self):
        u = self.request.user
        if not u.is_authenticated:
            return False
        if u.is_staff:
            return True
        if not u.roles.exists():
            return False
        return u.roles.filter(name="doctor").exists()


class SecretaryRequiredMixin(UserPassesTestMixin):
    """Allow access only to users with an active 'secretary' assignment."""

    def test_func(self):
        u = self.request.user
        if not u.is_authenticated:
            return False
        if u.is_staff:
            return True
        if not u.roles.exists():
            return False
        return u.roles.filter(name="secretary").exists() and \
            DrSecretary.objects.filter(secretary=u, is_active=True).exists()
