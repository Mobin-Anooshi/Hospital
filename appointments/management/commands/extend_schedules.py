"""
دستور مدیریتی برای تمدید خودکار نوبت‌های آینده
Run via cron: 0 1 * * * python manage.py extend_schedules

برای هر DrTiming فعال، اگر buffer نوبت‌های آینده کم شده باشد،
یک هفته جدید نوبت تولید می‌کند.
"""
from django.core.management.base import BaseCommand
from appointments.scheduling import extend_all_timings


class Command(BaseCommand):
    help = "تمدید خودکار نوبت‌های آینده بر اساس برنامه هفتگی پزشکان"

    def handle(self, *args, **options):
        result = extend_all_timings()
        self.stdout.write(self.style.SUCCESS(
            f"تمدید انجام شد: {result['timings_extended']} برنامه، "
            f"{result['slots_created']} نوبت جدید ایجاد شد."
        ))
