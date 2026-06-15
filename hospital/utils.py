from hospital.models import Hospital


def get_qiyasi_hospital():
    """Return the default Qiyasi Hospital instance, or None if not seeded."""
    return Hospital.objects.filter(title="بیمارستان غیاثی").first()
