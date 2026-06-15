"""
ماژول تولید خودکار نوبت‌ها بر اساس برنامه هفتگی پزشکان
Auto-generates DrVisitTimeSlots from DrTiming based on visit duration.
"""
from datetime import date, timedelta, datetime

WEEKDAY_MAP = {
    'SATURDAY': 5, 'SUNDAY': 6, 'MONDAY': 0,
    'TUESDAY': 1, 'WEDNESDAY': 2, 'THURSDAY': 3, 'FRIDAY': 4
}


def generate_slots_for_timing(timing, extend_weeks=None):
    """
    برای یک DrTiming، نوبت‌های آینده را بر اساس مدت ویزیت تولید می‌کند.

    Args:
        timing: DrTiming instance
        extend_weeks: اگر مشخص شود، به جای weeks_ahead این مقدار استفاده می‌شود
                       (برای extend خودکار توسط scheduler)

    Returns:
        تعداد نوبت‌های ایجاد شده
    """
    from appointments.models import DrVisitTimeSlots, VisitStatus

    target_weekday = WEEKDAY_MAP.get(timing.week_day)
    if target_weekday is None:
        return 0

    weeks = extend_weeks if extend_weeks is not None else timing.weeks_ahead
    duration = timing.visit_duration_minutes or 15

    def parse_hour(h_str):
        parts = h_str.strip().split(':')
        h = int(parts[0])
        m = int(parts[1]) if len(parts) > 1 else 0
        return h, m

    start_h, start_m = parse_hour(timing.start_hour)
    end_h, end_m = parse_hour(timing.end_hour)

    today = date.today()

    if timing.last_generated_date and timing.last_generated_date >= today:
        base_date = timing.last_generated_date + timedelta(days=1)
    else:
        base_date = today

    days_ahead = (target_weekday - base_date.weekday()) % 7
    first_date = base_date + timedelta(days=days_ahead)

    created_count = 0
    last_date = timing.last_generated_date or (today - timedelta(days=1))

    for week in range(weeks):
        slot_date = first_date + timedelta(weeks=week)

        current = datetime.combine(slot_date, datetime.min.time().replace(hour=start_h, minute=start_m))
        end_dt = datetime.combine(slot_date, datetime.min.time().replace(hour=end_h, minute=end_m))

        while current < end_dt:
            slot_end = current + timedelta(minutes=duration)
            if slot_end > end_dt:
                break

            obj, created = DrVisitTimeSlots.objects.get_or_create(
                dr_specialist=timing.dr_specialist,
                date=slot_date,
                start_hour=current.time(),
                defaults={
                    'end_hour': slot_end.time(),
                    'week_day': timing.week_day,
                    'status': VisitStatus.AVAILABLE,
                    'patient_name': '',
                    'patient_phone_number': '',
                    'patient_identity': '',
                }
            )
            if created:
                created_count += 1
            current = slot_end

        if slot_date > last_date:
            last_date = slot_date

    timing.last_generated_date = last_date
    timing.timeslots_created = True
    timing.save(update_fields=['last_generated_date', 'timeslots_created'])

    return created_count


def extend_all_timings():
    """
    برای استفاده در scheduler/cron — برای تمام DrTiming های فعال
    اگر به انتهای بازه تولید شده نزدیک شدیم، یک هفته دیگر اضافه می‌کند.

    منطق: اگر last_generated_date کمتر از (today + weeks_ahead*7 - 7) باشد،
    یعنی فقط یک هفته buffer باقی مانده، پس یک هفته جدید تولید کن.
    """
    from appointments.models import DrTiming

    today = date.today()
    total_created = 0
    timings_extended = 0

    for timing in DrTiming.objects.filter(is_used=True):
        if not timing.last_generated_date:
            count = generate_slots_for_timing(timing)
            total_created += count
            if count > 0:
                timings_extended += 1
            continue

        buffer_days = (timing.last_generated_date - today).days
        threshold_days = 7

        if buffer_days < threshold_days:
            count = generate_slots_for_timing(timing, extend_weeks=1)
            total_created += count
            if count > 0:
                timings_extended += 1

    return {
        'timings_extended': timings_extended,
        'slots_created': total_created,
    }
