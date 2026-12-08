from django import template
from datetime import datetime, timedelta

register = template.Library()

@register.filter
def add_days(value, days):
    """Suma o resta días a una fecha"""
    if not value:
        return value
    try:
        return value + timedelta(days=int(days))
    except:
        return value