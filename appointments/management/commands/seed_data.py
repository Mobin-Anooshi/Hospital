from datetime import date, time, timedelta

from django.core.management.base import BaseCommand

from accounts.models import Role, User
from appointments.models import (
    Clinic,
    DrSpecialist,
    DrVisitTimeSlots,
    Specialist,
    SpecialistClinic,
    VisitStatus,
    WeekDays,
)
from hospital.models import Address, Hospital


class Command(BaseCommand):
    help = "Seed test data: hospital, doctors, and available slots"

    def handle(self, *args, **options):
        # 1. Create hospital
        address, _ = Address.objects.get_or_create(
            street="خیابان نمونه",
            city="تهران",
            state="تهران",
            postal_code="1234567890",
            country="ایران",
            defaults={"detail": "پلاک ۱"},
        )
        hospital, _ = Hospital.objects.get_or_create(
            title="بیمارستان غیاثی",
            defaults={
                "address": address,
                "phone_number": "02112345678",
                "visit_reserve_fee": 50000,
            },
        )
        self.stdout.write(self.style.SUCCESS(f"Hospital: {hospital}"))

        # 2. Create roles
        for role_name in ["patient", "doctor", "secretary", "admin"]:
            Role.objects.get_or_create(name=role_name)
        self.stdout.write(self.style.SUCCESS("Roles created"))

        # 3. Create specialists
        specialist_names = ["قلب و عروق", "پوست و مو", "داخلی", "اطفال"]
        specialists = []
        for name in specialist_names:
            s, _ = Specialist.objects.get_or_create(speciality=name)
            specialists.append(s)
        self.stdout.write(self.style.SUCCESS(f"Specialists: {len(specialists)}"))

        # 4. Create clinics
        clinic_names = ["کلینیک ۱", "کلینیک ۲"]
        clinics = []
        for name in clinic_names:
            c, _ = Clinic.objects.get_or_create(title=name, defaults={"hospital": hospital})
            clinics.append(c)
        self.stdout.write(self.style.SUCCESS(f"Clinics: {len(clinics)}"))

        # 5. Create doctors
        doctors_data = [
            {"email": "doctor1@test.com", "first_name": "علی", "last_name": "احمدی", "specialist": specialists[0], "clinic": clinics[0]},
            {"email": "doctor2@test.com", "first_name": "مریم", "last_name": "رضایی", "specialist": specialists[1], "clinic": clinics[0]},
            {"email": "doctor3@test.com", "first_name": "حسن", "last_name": "محمدی", "specialist": specialists[2], "clinic": clinics[1]},
        ]
        for doc in doctors_data:
            user, created = User.objects.get_or_create(
                email=doc["email"],
                defaults={
                    "first_name": doc["first_name"],
                    "last_name": doc["last_name"],
                    "phone_number": "09121234567",
                },
            )
            if created:
                user.set_password("testpass123")
                user.save()
            user.roles.add(Role.objects.get(name="doctor"))

            sc, _ = SpecialistClinic.objects.get_or_create(
                specialist=doc["specialist"],
                clinic=doc["clinic"],
            )
            DrSpecialist.objects.get_or_create(
                doctor=user,
                specialist_clinic=sc,
                defaults={"visit_length": 15},
            )
        self.stdout.write(self.style.SUCCESS(f"Doctors: {len(doctors_data)}"))

        # 6. Create available slots for each doctor
        today = date.today()
        total_slots = 0
        for doc in doctors_data:
            user = User.objects.get(email=doc["email"])
            sc = SpecialistClinic.objects.get(specialist=doc["specialist"], clinic=doc["clinic"])
            dr = DrSpecialist.objects.get(doctor=user, specialist_clinic=sc)

            for i in range(1, 8):
                slot_date = today + timedelta(days=i)
                slot, created = DrVisitTimeSlots.objects.get_or_create(
                    dr_specialist=dr,
                    date=slot_date,
                    start_hour=time(9, 0),
                    defaults={
                        "end_hour": time(9, 15),
                        "week_day": WeekDays.MONDAY,
                        "status": VisitStatus.AVAILABLE,
                        "patient_name": "",
                        "patient_phone_number": "",
                        "patient_identity": "",
                    },
                )
                if created:
                    total_slots += 1

                slot2, created2 = DrVisitTimeSlots.objects.get_or_create(
                    dr_specialist=dr,
                    date=slot_date,
                    start_hour=time(10, 0),
                    defaults={
                        "end_hour": time(10, 15),
                        "week_day": WeekDays.MONDAY,
                        "status": VisitStatus.AVAILABLE,
                        "patient_name": "",
                        "patient_phone_number": "",
                        "patient_identity": "",
                    },
                )
                if created2:
                    total_slots += 1

        self.stdout.write(self.style.SUCCESS(f"Available slots created: {total_slots}"))

        # 7. Create a test patient
        patient, created = User.objects.get_or_create(
            email="patient@test.com",
            defaults={"first_name": "بیمار", "last_name": "نمونه", "phone_number": "09120000000"},
        )
        if created:
            patient.set_password("testpass123")
            patient.save()
        patient.roles.add(Role.objects.get(name="patient"))
        self.stdout.write(self.style.SUCCESS("Test patient: patient@test.com / testpass123"))

        self.stdout.write(self.style.SUCCESS("Done! Visit http://127.0.0.1:8000/appointments/doctors/"))
