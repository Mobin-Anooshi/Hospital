from hospital.models import Hospital


def get_qiyasi_hospital():
    return Hospital.objects.filter(title="بیمارستان قیاسی").first()
