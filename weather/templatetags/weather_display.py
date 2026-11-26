from django import template
from django.utils.translation import get_language
from weather.presentation import case_timezone, observation_label

register = template.Library()


@register.simple_tag
def weather_time(value, case):
    return observation_label(value, case_timezone(case), get_language()) or '—'
