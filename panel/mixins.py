from django.contrib.auth.mixins import UserPassesTestMixin


class PanelAccessMixin(UserPassesTestMixin):
    """Allow access only to staff users or users with the 'admin' role."""

    def test_func(self):
        user = self.request.user
        if not user.is_authenticated:
            return False
        if user.is_staff or user.is_superuser:
            return True
        return user.roles.filter(name="admin").exists()
