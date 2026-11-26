from django import template
from expert_reviews.content import message_display, record_display

register = template.Library()


@register.simple_tag
def consultation_message(message):
    return message_display(message)


@register.simple_tag
def consultation_text(record,field):
    return record_display(record,field)
