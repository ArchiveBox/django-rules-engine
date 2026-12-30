import json
from typing import ClassVar

from django import forms
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.html import format_html

from . import OPERATORS


class RuleQueryWidget(forms.HiddenInput):
    """Edit a JSONField with the same fields and comparisons the query accepts."""

    # Django renders hidden fields at the end of the form. Keep the visible
    # editor and validation errors in their normal field order.
    is_hidden = False

    class Media:
        css: ClassVar = {"all": ["django_rule_query/rules.css"]}
        js: ClassVar = ["django_rule_query/rules.js"]

    def __init__(self, rules, attrs=None):
        self.rules = rules
        super().__init__(attrs)

    def render(self, name, value, attrs=None, renderer=None):
        schema = {"fields": self.rules.schema(), "operators": OPERATORS}
        return format_html(
            '<div data-rule-query="{}"></div>{}',
            json.dumps(schema, cls=DjangoJSONEncoder),
            super().render(name, value, attrs, renderer),
        )
