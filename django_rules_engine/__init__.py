"""### `window.RuleQuery`

For a custom editor, load [rules.js](django_rules_engine/static/django_rules_engine/rules.js) and
call `window.RuleQuery(root, schema, options)` with a container and a schema containing
`fields` and `operators`. The [Django widget](django_rules_engine/widgets.py) sets these up
automatically for a form field.

Pass saved rules as `options.value`, then call `editor.render()`. In `options.onChange`, read
`editor.value` and write the updated rules to the form. Removing all rules returns `null`.
"""

from datetime import timedelta
from decimal import Decimal, InvalidOperation
from typing import cast

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Exists, Field, OuterRef, Q
from django.utils import timezone

OPERATORS = {
    "exact": "is",
    "not_exact": "is not",
    "icontains": "contains",
    "not_contains": "does not contain",
    "istartswith": "starts with",
    "iendswith": "ends with",
    "in": "is one of",
    "not_in": "is not one of",
    "gt": "is greater than",
    "gte": "is at least",
    "lt": "is less than",
    "lte": "is at most",
    "isnull": "is empty",
    "present": "is present",
    "past_days": "in the last days",
    "has_key": "has key",
}
UNITS = {"B": 1, "KB": 1000, "MB": 1000**2, "GB": 1000**3, "TB": 1000**4, "KiB": 1024, "MiB": 1024**2, "GiB": 1024**3}


def model_fields(model, names, *, exclude=(), related_apps=(), related_fields=None, max_depth=0):
    # Map allowed field paths to Django fields and a flag indicating whether the path can match multiple related records.

    # Use explicit field names to control what users can search. With `names="__all__"`, `related_apps`
    # and `max_depth` control which related models to explore.
    root = model
    discover = names == "__all__"

    fields = {}

    def visit(model, prefix="", multi=False, ancestors=()):
        for field in model._meta.get_fields():
            if field.hidden or field.name.startswith("_") or field.name in exclude:
                continue
            path = prefix + field.name
            if field.is_relation:
                related = field.related_model
                if not related or (discover and (related in ancestors or related is root)):
                    continue
                many = multi or field.one_to_many or field.many_to_many
                if discover:
                    fields[path] = (related._meta.pk, many)
                    if len(ancestors) < max_depth and related._meta.app_label in related_apps:
                        visit(related, path + "__", many, (*ancestors, model))
                    elif related_fields:
                        # Expose only the named attributes on sensitive related
                        # models such as user accounts, even at the depth limit.
                        for name in related_fields.get(related._meta.label_lower, ()):
                            fields[path + "__" + name] = (related._meta.get_field(name), many)
                    continue
                # Allowing a related field must not also expose its siblings or
                # the related primary key. Only follow explicitly named paths.
                if path in names:
                    fields[path] = (related._meta.pk, many)
                if any(name.startswith(path + "__") for name in names):
                    visit(related, path + "__", many)
            elif (discover or path in names) and not isinstance(field, models.BinaryField):
                fields[path] = (getattr(field, "output_field", field), multi)

    visit(model)
    return fields


def field_spec(model, name, field):
    labels = []
    descriptor = field
    for part in name.split("__"):
        if model is None:
            raise ValueError(name)
        descriptor = model._meta.get_field(part)
        if descriptor.is_relation and descriptor.related_model is not None:
            model = descriptor.related_model
            label = model._meta.verbose_name_plural if descriptor.one_to_many or descriptor.many_to_many else model._meta.verbose_name
        else:
            label = cast(Field, descriptor).verbose_name
        labels.append(str(label).capitalize())
    if isinstance(field, models.BooleanField):
        kind, lookups = "boolean", ["exact", "not_exact", "isnull", "present"]
    elif isinstance(field, (models.IntegerField, models.FloatField, models.DecimalField)):
        kind, lookups = "number", ["exact", "not_exact", "gt", "gte", "lt", "lte", "in", "not_in", "isnull", "present"]
    elif isinstance(field, (models.DateField, models.TimeField)):
        kind, lookups = "date", ["exact", "gt", "gte", "lt", "lte", "past_days", "isnull", "present"]
    elif isinstance(field, models.JSONField):
        kind, lookups = "json", ["exact", "not_exact", "has_key", "isnull", "present"]
    else:
        kind, lookups = (
            "text",
            ["exact", "not_exact", "icontains", "not_contains", "istartswith", "iendswith", "in", "not_in", "isnull", "present"],
        )
    return {
        "name": name,
        "label": " → ".join(labels),
        "type": kind,
        "operators": lookups,
        "choices": list(field.flatchoices) if field.choices else [],
        "related_model": descriptor.related_model._meta.label_lower if descriptor.related_model is not None else None,
        "units": list(UNITS) if kind == "number" and ("bytes" in str(field.help_text).lower() or name.endswith("_size")) else [],
    }


def clean_field_value(field, spec, lookup, value):
    # Validate a comparison value against the model field and its schema. Return the Django lookup and converted value.
    if lookup in {"isnull", "present"}:
        value, lookup = lookup == "isnull", "isnull"
    elif lookup == "past_days":
        try:
            days = int(value)
            if not 0 <= days <= 365000:
                raise ValueError
            value = timezone.now() - timedelta(days=days)
            if not isinstance(field, models.DateTimeField):
                value = value.date()
            lookup = "gte"
        except (ValueError, TypeError, OverflowError) as error:
            raise ValidationError("Enter a valid number of days.") from error
    else:
        values = value if lookup == "in" else [value]
        if not isinstance(values, list) or not values or len(values) > 100:
            raise ValidationError("Enter between 1 and 100 values.")
        cleaned = []
        for item in values:
            try:
                if isinstance(item, dict) and spec["units"]:
                    amount = Decimal(str(item["amount"])) * UNITS[item["unit"]]
                    if not amount.is_finite() or amount != amount.to_integral_value():
                        raise ValueError
                    item = int(amount)
                if lookup != "has_key":
                    item = field.clean(item, None)
                    if isinstance(field, models.DateTimeField) and item is not None and settings.USE_TZ and timezone.is_naive(item):
                        item = timezone.make_aware(item, timezone.get_default_timezone())
                if lookup in {"icontains", "istartswith", "iendswith"} and not item:
                    raise ValueError
                cleaned.append(item)
            except (ValueError, TypeError, KeyError, InvalidOperation, OverflowError) as error:
                raise ValidationError("Enter a valid value for this field.") from error
        value = cleaned if lookup == "in" else cleaned[0]
    return lookup, value


NEGATIVE_LOOKUPS = {"not_exact": "exact", "not_contains": "icontains", "not_in": "in"}


class RuleQuery:
    """Create a `RuleQuery` for a Django model and the field names users may filter on. It reads the model’s
    field types and choices to build the comparisons returned by `schema()`.

    When a form is submitted or a saved rule is reopened, call `compile(rules)` with a condition or
    group. It returns a Django `Q` object for `queryset.filter()` or raises `ValidationError`. Your app
    controls which records are visible and where to save the rules.
    """

    def __init__(self, model, fields):
        self.model = model
        self.fields = model_fields(model, tuple(fields))
        self.specs = {spec["name"]: spec for spec in self.schema()}

    def schema(self):
        # List each allowed field with its label, type, comparisons, choices and units for a filter editor.
        return [field_spec(self.model, name, field) for name, (field, _) in self.fields.items()]

    def compile(self, rules, **context):
        # Turn a rule or an `AND`, `OR` or `NOT` group into a Django `Q` condition for `queryset.filter()`.

        # Each rule contains `field`, `lookup` and `value`. Invalid rules raise `ValidationError`. A query can
        # contain up to 100 conditions and groups in total, nested at most eight levels deep.
        count = 0

        def build(node, depth=0):
            nonlocal count
            count += 1
            if count > 100 or depth > 8 or not isinstance(node, dict):
                raise ValidationError("Use at most 100 rules and 8 nested groups.")
            return self.compile_node(node, build, depth, **context)

        return build(rules)

    def compile_node(self, node, build, depth, **context):
        if "op" in node:
            op, children = node.get("op"), node.get("rules")
            if (
                op not in ("AND", "OR", "NOT")
                or not isinstance(children, list)
                or not 1 <= len(children) <= 2
                or (op == "NOT" and len(children) != 1)
            ):
                raise ValidationError("AND/OR groups take one or two members; NOT takes one group or condition.")
            parts = [build(child, depth + 1) for child in children]
            result = parts[0]
            for part in parts[1:]:
                result = result & part if op == "AND" else result | part
            if op == "NOT":
                # SQLite can seek IS NULL, but NOT (column IS NOT NULL)
                # scans the index. Keep simple null predicates sargable.
                if len(result.children) == 1 and isinstance(result.children[0], tuple) and result.children[0][0].endswith("__isnull"):
                    name, value = result.children[0]
                    return Q(**{name: not value})
                return ~result
            return result
        name, lookup, value = node.get("field"), node.get("lookup"), node.get("value")
        spec = self.specs.get(name) if isinstance(name, str) else None
        if not spec or not isinstance(lookup, str) or lookup not in spec["operators"]:
            raise ValidationError("Choose a supported model field and comparison.")
        return self.compile_field(name, lookup, value, **context)

    def compile_field(self, name, lookup, value):
        negative = lookup in NEGATIVE_LOOKUPS
        lookup = NEGATIVE_LOOKUPS.get(lookup, lookup)
        field, multi = self.fields[name]
        lookup, value = clean_field_value(field, self.specs[name], lookup, value)
        if multi:
            # A join would duplicate the parent row for each matching child.
            # Separate EXISTS predicates can also match different children.
            result = Q(Exists(self.model._default_manager.filter(pk=OuterRef("pk")).filter(**{f"{name}__{lookup}": value})))
        else:
            result = Q(**{f"{name}__{lookup}": value})
        return ~result if negative else result
