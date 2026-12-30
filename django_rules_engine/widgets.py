import json
from typing import ClassVar

from django import forms
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.html import format_html

from . import OPERATORS


class RuleQueryWidget(forms.HiddenInput):
    """Attach this widget to a form’s JSON field and pass it the same `RuleQuery` used for validation.

    Django renders the editor using the allowed fields. As users change filters, the browser updates a
    hidden input with the rules. Include `{{ form.media }}` to load the editor.
    """

    # Django renders hidden fields at the end of the form. Keep the visible
    # editor and validation errors in their normal field order.
    is_hidden = False

    class Media:
        css: ClassVar = {"all": ["django_rules_engine/rules.css"]}
        js: ClassVar = ["django_rules_engine/rules.js"]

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
