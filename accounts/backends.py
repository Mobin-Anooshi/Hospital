from django.contrib.auth import get_user_model

User = get_user_model()


class UsernameOrEmailBackend:
    """Authenticate via username@qiyasi.local (new users) or direct email (admin/staff)."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None or password is None:
            return None

        # Try username@qiyasi.local first (phone-based registration)
        try:
            user = User.objects.get(email=f"{username}@qiyasi.local")
            if user.check_password(password):
                return user
        except User.DoesNotExist:
            pass

        # Try direct email (admin/staff/doctor accounts)
        try:
            user = User.objects.get(email=username)
            if user.check_password(password):
                return user
        except User.DoesNotExist:
            pass

        return None

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None
