from django.conf import settings
from django.db import models

from common.models import TimeStampedModel, UUIDModel


class Specialist(UUIDModel, TimeStampedModel):
    speciality = models.CharField(max_length=255, unique=True)

    class Meta:
        db_table = "specialists"
        verbose_name = "Specialist"
        verbose_name_plural = "Specialists"

    def __str__(self):
        return self.speciality


class Degree(UUIDModel, TimeStampedModel):
    name = models.CharField(max_length=255)

    class Meta:
        db_table = "degrees"
        verbose_name = "Degree"
        verbose_name_plural = "Degrees"

    def __str__(self):
        return self.name


class Clinic(UUIDModel, TimeStampedModel):
    title = models.CharField(max_length=255)
    hospital = models.ForeignKey(
        "hospital.Hospital",
        on_delete=models.CASCADE,
        related_name="clinics",
    )

    class Meta:
        db_table = "clinics"
        verbose_name = "Clinic"
        verbose_name_plural = "Clinics"

    def __str__(self):
        return self.title


class Education(UUIDModel, TimeStampedModel):
    degree = models.ForeignKey(
        Degree,
        on_delete=models.CASCADE,
        related_name="educations",
    )
    name = models.CharField(max_length=255)

    class Meta:
        db_table = "educations"
        verbose_name = "Education"
        verbose_name_plural = "Educations"

    def __str__(self):
        return f"{self.degree.name} - {self.name}"


class SpecialistClinic(UUIDModel, TimeStampedModel):
    specialist = models.ForeignKey(
        Specialist,
        on_delete=models.CASCADE,
        related_name="specialist_clinics",
    )
    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.CASCADE,
        related_name="specialist_clinics",
    )

    class Meta:
        db_table = "specialist_clinics"
        verbose_name = "Specialist Clinic"
        verbose_name_plural = "Specialist Clinics"

    def __str__(self):
        return f"{self.specialist} at {self.clinic}"


class DrSpecialist(UUIDModel, TimeStampedModel):
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="doctor_specialists",
    )
    specialist_clinic = models.ForeignKey(
        SpecialistClinic,
        on_delete=models.CASCADE,
        related_name="doctor_specialists",
    )
    average_rate = models.FloatField(default=0)
    rate_count = models.IntegerField(default=0)
    rate_sum = models.IntegerField(default=0)
    comment_count = models.IntegerField(default=0)
    visit_length = models.IntegerField(default=10, help_text="Visit length in minutes")

    class Meta:
        db_table = "dr_specialists"
        verbose_name = "Doctor Specialist"
        verbose_name_plural = "Doctor Specialists"

    def __str__(self):
        return f"{self.doctor} - {self.specialist_clinic}"


class DrSecretary(UUIDModel, TimeStampedModel):
    dr_specialist = models.ForeignKey(
        DrSpecialist,
        on_delete=models.CASCADE,
        related_name="secretaries",
    )
    secretary = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="doctor_secretaries",
    )
    is_active = models.BooleanField(default=True)
    finish_date = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "dr_secretaries"
        verbose_name = "Doctor Secretary"
        verbose_name_plural = "Doctor Secretaries"

    def __str__(self):
        return f"{self.secretary} → {self.dr_specialist}"


class DrExtraInfo(UUIDModel, TimeStampedModel):
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="doctor_extra_infos",
    )
    information = models.TextField(blank=True, default="")
    education = models.ForeignKey(
        Education,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="doctor_extra_infos",
    )

    class Meta:
        db_table = "dr_extra_infos"
        verbose_name = "Doctor Extra Info"
        verbose_name_plural = "Doctor Extra Infos"

    def __str__(self):
        return f"Extra info for {self.doctor}"


# ---------------------------------------------------------------------------
# Phase 3 — Timing & Availability
# ---------------------------------------------------------------------------


class WeekDays(models.TextChoices):
    SATURDAY = "SATURDAY", "Saturday"
    SUNDAY = "SUNDAY", "Sunday"
    MONDAY = "MONDAY", "Monday"
    TUESDAY = "TUESDAY", "Tuesday"
    WEDNESDAY = "WEDNESDAY", "Wednesday"
    THURSDAY = "THURSDAY", "Thursday"
    FRIDAY = "FRIDAY", "Friday"


class VisitType(models.TextChoices):
    PHYSICAL = "PHYSICAL", "Physical"
    ONLINE = "ONLINE", "Online"


class VisitStatus(models.TextChoices):
    VISITED = "VISITED", "Visited"
    WAITING_FOR_VISIT = "WAITING_FOR_VISIT", "Waiting For Visit"
    CANCEL = "CANCEL", "Cancel"
    AVAILABLE = "AVAILABLE", "Available"
    CANCEL_BY_DOCTOR = "CANCEL_BY_DOCTOR", "Cancel By Doctor"
    RESERVED = "RESERVED", "Reserved"
    RESERVED_BY_PAY = "RESERVED_BY_PAY", "Reserved By Pay"
    ABSENT = "ABSENT", "Absent"


class DrAvailability(UUIDModel, TimeStampedModel):
    """A doctor's availability window on a specific date.

    Unique together: (dr_specialist, date, start_hour) — prevents duplicate
    availability slots for the same doctor at the same time.
    """

    class Meta:
        db_table = "dr_availabilities"
        verbose_name = "Doctor Availability"
        verbose_name_plural = "Doctor Availabilities"
        unique_together = ("dr_specialist", "date", "start_hour")

    dr_specialist = models.ForeignKey(
        DrSpecialist,
        on_delete=models.CASCADE,
        related_name="availabilities",
    )
    date = models.DateField()
    week_day = models.CharField(
        max_length=10,
        choices=WeekDays.choices,
    )
    start_hour = models.CharField(max_length=10)
    end_hour = models.CharField(max_length=10)
    remained_capacity = models.IntegerField(default=0)
    visit_type = models.CharField(
        max_length=10,
        choices=VisitType.choices,
        default=VisitType.PHYSICAL,
    )

    def __str__(self):
        return f"{self.dr_specialist} — {self.date} {self.start_hour}-{self.end_hour}"


class DrTiming(UUIDModel, TimeStampedModel):
    """A doctor's recurring weekly timing pattern (per weekday).

    Represents the template from which individual DrAvailability slots
    and DrVisitTimeSlots are generated.
    """

    class Meta:
        db_table = "dr_timings"
        verbose_name = "Doctor Timing"
        verbose_name_plural = "Doctor Timings"

    dr_specialist = models.ForeignKey(
        DrSpecialist,
        on_delete=models.CASCADE,
        related_name="timings",
    )
    week_day = models.CharField(
        max_length=10,
        choices=WeekDays.choices,
    )
    start_hour = models.CharField(max_length=10)
    end_hour = models.CharField(max_length=10)
    visit_duration_minutes = models.PositiveIntegerField(
        default=15,
        verbose_name="مدت زمان هر ویزیت (دقیقه)",
    )
    weeks_ahead = models.PositiveIntegerField(
        default=2,
        verbose_name="تعداد هفته‌های از پیش تولید شده",
    )
    last_generated_date = models.DateField(
        null=True, blank=True,
        verbose_name="آخرین تاریخ تولید شده",
    )
    timeslots_created = models.BooleanField(default=False)
    is_used = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.dr_specialist} — {self.get_week_day_display()} {self.start_hour}-{self.end_hour}"


class DrVisitLength(UUIDModel, TimeStampedModel):
    """Per-doctor, per-hospital visit length override (in minutes).

    When null on DrSpecialist, falls back to the default visit_length=10.
    This model allows different hospitals to have different consultation
    durations for the same doctor.
    """

    class Meta:
        db_table = "dr_visit_lengths"
        verbose_name = "Doctor Visit Length"
        verbose_name_plural = "Doctor Visit Lengths"

    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="visit_lengths",
    )
    hospital = models.ForeignKey(
        "hospital.Hospital",
        on_delete=models.CASCADE,
        related_name="doctor_visit_lengths",
    )
    visit_length = models.IntegerField(help_text="Visit length in minutes")

    def __str__(self):
        return f"{self.doctor} @ {self.hospital} — {self.visit_length} min"


class DrVisitTimeSlots(UUIDModel, TimeStampedModel):
    """Concrete, bookable time slot for a doctor on a specific date.

    Unique together: (dr_specialist, date, start_hour).
    Holds patient booking information directly on the slot.
    """

    class Meta:
        db_table = "dr_visit_time_slots"
        verbose_name = "Doctor Visit Time Slot"
        verbose_name_plural = "Doctor Visit Time Slots"
        unique_together = ("dr_specialist", "date", "start_hour")

    dr_specialist = models.ForeignKey(
        DrSpecialist,
        on_delete=models.CASCADE,
        related_name="visit_time_slots",
    )
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_visit_slots",
    )
    start_hour = models.TimeField()
    end_hour = models.TimeField()
    week_day = models.CharField(
        max_length=10,
        choices=WeekDays.choices,
    )
    date = models.DateField()
    status = models.CharField(
        max_length=20,
        choices=VisitStatus.choices,
        default=VisitStatus.AVAILABLE,
    )
    patient_name = models.CharField(max_length=255, blank=True, default="")
    patient_phone_number = models.CharField(max_length=20, blank=True, default="")
    patient_identity = models.CharField(max_length=50, blank=True, default="")
    patient_gender = models.CharField(max_length=10, blank=True, default="")
    paid_money = models.DecimalField(
        max_digits=12, decimal_places=2, default=0.00
    )

    def __str__(self):
        return f"{self.dr_specialist} — {self.date} {self.start_hour}-{self.end_hour} [{self.status}]"


class HospitalTimingConfig(UUIDModel, TimeStampedModel):
    """Hospital-level configuration for appointment booking window.

    week_limit_toReserve: how many weeks in advance patients can book.
    """

    class Meta:
        db_table = "hospital_timing_configs"
        verbose_name = "Hospital Timing Config"
        verbose_name_plural = "Hospital Timing Configs"

    hospital = models.ForeignKey(
        "hospital.Hospital",
        on_delete=models.CASCADE,
        related_name="timing_configs",
    )
    week_limit_to_reserve = models.IntegerField(
        default=4,
        help_text="Number of weeks in advance a patient can reserve",
    )

    def __str__(self):
        return f"{self.hospital} — {self.week_limit_to_reserve} weeks"


# ---------------------------------------------------------------------------
# Phase 4 — Polling & Comments
# ---------------------------------------------------------------------------


class PollQuestions(UUIDModel, TimeStampedModel):
    """A poll/rating question associated with a hospital."""

    class Meta:
        db_table = "poll_questions"
        verbose_name = "Poll Question"
        verbose_name_plural = "Poll Questions"

    hospital = models.ForeignKey(
        "hospital.Hospital",
        on_delete=models.CASCADE,
        related_name="poll_questions",
    )
    question = models.CharField(max_length=500)

    def __str__(self):
        return f"{self.hospital} — {self.question[:80]}"


class PollAnswer(UUIDModel, TimeStampedModel):
    """A doctor's answer to a poll question within a hospital context.

    The 'question' field references the PollQuestions entity (renamed from
    the misleading Java field name 'answer').  'answer_value' is the
    integer rating provided by the doctor.
    """

    class Meta:
        db_table = "poll_answers"
        verbose_name = "Poll Answer"
        verbose_name_plural = "Poll Answers"

    question = models.ForeignKey(
        PollQuestions,
        on_delete=models.CASCADE,
        related_name="answers",
    )
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="poll_answers",
    )
    hospital = models.ForeignKey(
        "hospital.Hospital",
        on_delete=models.CASCADE,
        related_name="poll_answers",
    )
    answer_value = models.IntegerField()

    def __str__(self):
        return f"{self.doctor} — {self.question}: {self.answer_value}"


class PatientComments(UUIDModel, TimeStampedModel):
    """Patient-submitted comments (reviews) about a doctor."""

    class Meta:
        db_table = "patient_comments"
        verbose_name = "Patient Comment"
        verbose_name_plural = "Patient Comments"

    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="patient_comments",
    )
    comment = models.TextField()
    like_count = models.IntegerField(default=0)

    def __str__(self):
        return f"Comment on {self.doctor} — {self.comment[:80]}"


class NobatCancelHistory(UUIDModel, TimeStampedModel):
    """Audit trail of cancelled appointments (nobat = appointment)."""

    class Meta:
        db_table = "nobat_cancel_histories"
        verbose_name = "Nobat Cancel History"
        verbose_name_plural = "Nobat Cancel Histories"

    dr_visit_time_slot = models.ForeignKey(
        DrVisitTimeSlots,
        on_delete=models.CASCADE,
        related_name="cancel_histories",
    )
    cancel_time = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Cancelled: {self.dr_visit_time_slot} @ {self.cancel_time}"
