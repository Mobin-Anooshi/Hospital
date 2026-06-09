from django.contrib import admin

from appointments.models import (
    Clinic,
    Degree,
    DrAvailability,
    DrExtraInfo,
    DrSecretary,
    DrSpecialist,
    DrTiming,
    DrVisitLength,
    DrVisitTimeSlots,
    Education,
    HospitalTimingConfig,
    NobatCancelHistory,
    PatientComments,
    PollAnswer,
    PollQuestions,
    Specialist,
    SpecialistClinic,
)


@admin.register(Specialist)
class SpecialistAdmin(admin.ModelAdmin):
    list_display = ("speciality", "created_at")
    search_fields = ("speciality",)


@admin.register(Degree)
class DegreeAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at")
    search_fields = ("name",)


@admin.register(Clinic)
class ClinicAdmin(admin.ModelAdmin):
    list_display = ("title", "hospital", "created_at")
    search_fields = ("title", "hospital__title")
    list_filter = ("hospital",)


@admin.register(Education)
class EducationAdmin(admin.ModelAdmin):
    list_display = ("degree", "name", "created_at")
    search_fields = ("name", "degree__name")
    list_filter = ("degree",)


@admin.register(SpecialistClinic)
class SpecialistClinicAdmin(admin.ModelAdmin):
    list_display = ("specialist", "clinic", "created_at")
    search_fields = ("specialist__speciality", "clinic__title")
    list_filter = ("specialist", "clinic")


@admin.register(DrSpecialist)
class DrSpecialistAdmin(admin.ModelAdmin):
    list_display = ("doctor", "specialist_clinic", "average_rate", "rate_count", "visit_length")
    search_fields = ("doctor__email", "specialist_clinic__specialist__speciality")
    list_filter = ("specialist_clinic__specialist",)


@admin.register(DrSecretary)
class DrSecretaryAdmin(admin.ModelAdmin):
    list_display = ("secretary", "dr_specialist", "is_active", "finish_date")
    search_fields = ("secretary__email", "dr_specialist__doctor__email")
    list_filter = ("is_active",)


@admin.register(DrExtraInfo)
class DrExtraInfoAdmin(admin.ModelAdmin):
    list_display = ("doctor", "education", "information")
    search_fields = ("doctor__email",)


@admin.register(DrAvailability)
class DrAvailabilityAdmin(admin.ModelAdmin):
    list_display = ("dr_specialist", "date", "week_day", "start_hour", "end_hour", "remained_capacity", "visit_type")
    search_fields = ("dr_specialist__doctor__email",)
    list_filter = ("date", "week_day", "visit_type")


@admin.register(DrTiming)
class DrTimingAdmin(admin.ModelAdmin):
    list_display = ("dr_specialist", "week_day", "start_hour", "end_hour", "is_used")
    search_fields = ("dr_specialist__doctor__email",)
    list_filter = ("week_day", "is_used")


@admin.register(DrVisitLength)
class DrVisitLengthAdmin(admin.ModelAdmin):
    list_display = ("doctor", "hospital", "visit_length")
    search_fields = ("doctor__email", "hospital__title")
    list_filter = ("hospital",)


@admin.register(DrVisitTimeSlots)
class DrVisitTimeSlotsAdmin(admin.ModelAdmin):
    list_display = ("dr_specialist", "date", "start_hour", "end_hour", "status", "patient_name", "paid_money")
    search_fields = ("dr_specialist__doctor__email", "patient_name")
    list_filter = ("date", "status", "week_day")


@admin.register(HospitalTimingConfig)
class HospitalTimingConfigAdmin(admin.ModelAdmin):
    list_display = ("hospital", "week_limit_to_reserve")
    search_fields = ("hospital__title",)
    list_filter = ("week_limit_to_reserve",)


@admin.register(PollQuestions)
class PollQuestionsAdmin(admin.ModelAdmin):
    list_display = ("hospital", "question")
    search_fields = ("hospital__title", "question")
    list_filter = ("hospital",)


@admin.register(PollAnswer)
class PollAnswerAdmin(admin.ModelAdmin):
    list_display = ("doctor", "question", "hospital", "answer_value")
    search_fields = ("doctor__email", "question__question")
    list_filter = ("hospital",)


@admin.register(PatientComments)
class PatientCommentsAdmin(admin.ModelAdmin):
    list_display = ("doctor", "comment", "like_count", "created_at")
    search_fields = ("doctor__email", "comment")
    list_filter = ("created_at",)


@admin.register(NobatCancelHistory)
class NobatCancelHistoryAdmin(admin.ModelAdmin):
    list_display = ("dr_visit_time_slot", "cancel_time")
    search_fields = ("dr_visit_time_slot__dr_specialist__doctor__email",)
    list_filter = ("cancel_time",)
