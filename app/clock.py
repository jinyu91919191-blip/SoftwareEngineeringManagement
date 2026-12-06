from datetime import datetime, timezone, timedelta, time
from zoneinfo import ZoneInfo
from flask import current_app

TZ = ZoneInfo('Asia/Shanghai')
SLOTS = {'S1': ('08:00', '10:00'), 'S2': ('10:00', '12:00'), 'S3': ('14:00', '16:00')}


def now():
    provider = current_app.config.get('CLOCK')
    value = provider() if provider else datetime.now(timezone.utc)
    if value.tzinfo is None:
        raise ValueError('CLOCK must return an aware datetime')
    return value.astimezone(timezone.utc)


def stamp(value=None):
    return (value or now()).astimezone(timezone.utc).isoformat(timespec='microseconds')


def local(value):
    return datetime.fromisoformat(value).astimezone(TZ)


def business_day():
    return now().astimezone(TZ).date()


def bounds(day, code):
    start, end = SLOTS[code]
    return tuple(stamp(datetime.combine(day, time.fromisoformat(t), TZ)) for t in (start, end))


def window(day):
    return business_day() <= day <= business_day() + timedelta(days=6)
