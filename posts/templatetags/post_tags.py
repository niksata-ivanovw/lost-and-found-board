from datetime import datetime

from django import template
from django.utils import timezone

register = template.Library()

STATUS_CLASSES = {
    'open': 'text-bg-success',
    'resolved': 'text-bg-primary',
    'archived': 'text-bg-secondary',
    'hidden': 'text-bg-dark'
}
KIND_CLASSES = {
    'lost': 'text-bg-danger',
    'found': 'text-bg-success'
}

@register.filter
def days_ago(value):
    if not value:
        return ''
    if isinstance(value, datetime):
        value = timezone.localtime(value).date()
    days = (timezone.localdate() - value).days
    if days <= 0:
        return 'today'
    if days == 1:
        return 'yesterday'
    return f"{days} days ago"

@register.filter
def status_badge(status):
    return STATUS_CLASSES.get(status, 'text-bg-light')

@register.filter
def kind_badge(kind):
    return KIND_CLASSES.get(kind, 'text-bg-light')