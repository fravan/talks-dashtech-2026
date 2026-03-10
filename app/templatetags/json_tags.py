import json

from django import template

register = template.Library()


@register.filter
def json_pretty(value):
    return json.dumps(value, indent=2)
