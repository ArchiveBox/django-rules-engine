# django-rules-engine

[![Tests](https://github.com/ArchiveBox/django-rules-engine/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/ArchiveBox/django-rules-engine/actions/workflows/tests.yml)
![Django 5.2+](https://img.shields.io/badge/Django-5.2%2B-0C4B33?logo=django&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-306998?logo=python&logoColor=white)

🔎 **Build and save search filters with a visual editor in Django.**

- Combine conditions with **AND**, **OR** and **NOT**.
- Filter by text, numbers, dates or a list of choices.
- Keep searches current with date ranges relative to today.
- Search related records and remove duplicate matches.

![Nested filters for programming language and license](https://raw.githubusercontent.com/ArchiveBox/django-rules-engine/main/docs/images/rules.png)

Use [`RuleQueryWidget`](#rulequerywidget) for a Django form, [`window.RuleQuery`](#windowrulequery) for a custom editor, or [`RuleQuery`](#rulequery) to run saved conditions in Python.

1. **Install**

   ```sh
   uv add django-rules-engine
   ```

2. **`forms.py` · [model fields](https://github.com/ArchiveBox/django-rules-engine/blob/main/tests/projects/models.py)**

   ```python
   from projects.models import Project
   from django_rules_engine import RuleQuery

   rules = RuleQuery(Project, fields=["language", "license"])
   ```

3. **`settings.py` · visual editor**

   ```python
   INSTALLED_APPS += ["django_rules_engine"]
   ```

4. **`forms.py` · [form field](https://github.com/ArchiveBox/django-rules-engine/blob/main/tests/urls.py)**

   ```python
   from django import forms
   from django_rules_engine.widgets import RuleQueryWidget


   class SearchForm(forms.Form):
       filters = forms.JSONField(widget=RuleQueryWidget(rules), required=False)

       def clean_filters(self):
           value = self.cleaned_data["filters"]
           return rules.compile(value) if value else None
   ```

5. **Template**

   ```django
   {{ form.media }}
   <form method="get">
       {{ form.filters.errors }}
       {{ form.filters }}
       <button>Filter</button>
   </form>
   ```

6. **`views.py` · filter a queryset**

   ```python
   from .forms import SearchForm
   from .models import Project

   form = SearchForm(request.GET or None)
   matches = Project.objects.all()
   if form.is_valid() and form.cleaned_data["filters"]:
       matches = matches.filter(form.cleaned_data["filters"])
   ```

<img src="https://raw.githubusercontent.com/ArchiveBox/django-rules-engine/main/docs/images/mobile.png" width="340" alt="Negated group of license filters on a phone">

7. **Django shell · Apply saved rules directly**

   ```python
   from projects.models import Project
   from django_rules_engine import RuleQuery

   rules = RuleQuery(Project, fields=["language", "license"])
   python = {"field": "language", "lookup": "exact", "value": "Python"}
   matches = Project.objects.filter(rules.compile(python))
   ```

![Filtering by language selects Django, FastAPI, Flask and Requests](https://raw.githubusercontent.com/ArchiveBox/django-rules-engine/main/docs/images/python.png)

- **`AND`** requires all conditions. **`OR`** requires at least one.

```python
mit = {"field": "license", "lookup": "exact", "value": "MIT"}
apache = {"field": "license", "lookup": "exact", "value": "Apache-2.0"}
licenses = {"op": "OR", "rules": [mit, apache]}
selection = {"op": "AND", "rules": [python, licenses]}
matches = Project.objects.filter(rules.compile(selection))
```

![FastAPI and Requests match the language and license rules](https://raw.githubusercontent.com/ArchiveBox/django-rules-engine/main/docs/images/licenses.png)

- **`NOT`** excludes matches for the entire group.

![Django and Flask remain after excluding MIT and Apache-2.0](https://raw.githubusercontent.com/ArchiveBox/django-rules-engine/main/docs/images/remaining.png)

- **Relative dates** · `past_days` counts back from the day the filter runs.
- **File sizes** · Numeric fields ending in `_size` or mentioning bytes in their help text accept units such as MB and GiB.
- **Related fields** · `items__product__name` filters invoices by product name.
- **Access** · Apply the compiled condition to a queryset of records the current user can see.

[Django Q objects](https://docs.djangoproject.com/en/5.2/topics/db/queries/#complex-lookups-with-q-objects) · django-filter ([PyPI](https://pypi.org/project/django-filter/), [GitHub](https://github.com/carltongibson/django-filter)) · [ArchiveBox query filters](https://github.com/ArchiveBox/ArchiveBox/blob/dev/archivebox/search/advanced.py)

## API Reference

[`window.RuleQuery`](#windowrulequery) · [`model_fields`](#model_fields) · [`field_spec`](#field_spec) · [`clean_field_value`](#clean_field_value) · [`RuleQuery`](#rulequery) · [`RuleQueryWidget`](#rulequerywidget)

### `window.RuleQuery`

For a custom editor, load [rules.js](https://github.com/ArchiveBox/django-rules-engine/blob/main/django_rules_engine/static/django_rules_engine/rules.js) and
call `window.RuleQuery(root, schema, options)` with a container and a schema containing
`fields` and `operators`. The [Django widget](https://github.com/ArchiveBox/django-rules-engine/blob/main/django_rules_engine/widgets.py) sets these up
automatically for a form field.

Pass saved rules as `options.value`, then call `editor.render()`. In `options.onChange`, read
`editor.value` and write the updated rules to the form. Removing all rules returns `null`.

### `model_fields`

[`from django_rules_engine import model_fields`](https://github.com/ArchiveBox/django-rules-engine/blob/main/django_rules_engine/__init__.py#L43)

```python
def model_fields(model, names, *, exclude=(), related_apps=(), related_fields=None, max_depth=0): ...
```

Use explicit field names to control what users can search. With `names="__all__"`, `related_apps`
and `max_depth` control which related models to explore.

### `field_spec`

[`from django_rules_engine import field_spec`](https://github.com/ArchiveBox/django-rules-engine/blob/main/django_rules_engine/__init__.py#L87)

```python
def field_spec(model, name, field): ...
```

### `clean_field_value`

[`from django_rules_engine import clean_field_value`](https://github.com/ArchiveBox/django-rules-engine/blob/main/django_rules_engine/__init__.py#L124)

```python
def clean_field_value(field, spec, lookup, value): ...
```

Validate a comparison value against the model field and its schema. Return the Django lookup and converted value.

### `RuleQuery`

[`from django_rules_engine import RuleQuery`](https://github.com/ArchiveBox/django-rules-engine/blob/main/django_rules_engine/__init__.py#L167)

```python
class RuleQuery:
    def __init__(self, model, fields): ...

    def schema(self): ...

    def compile(self, rules, **context): ...

    def compile_node(self, node, build, depth, **context): ...

    def compile_field(self, name, lookup, value): ...
```

Create a `RuleQuery` for a Django model and the field names users may filter on. It reads the model’s
field types and choices to build the comparisons returned by [`schema()`](#rulequeryschema).

Save the filter conditions so the same report can run against current data. Call `compile(rules)` each time
the report opens. Apply the result to records the reader can access. Invalid rules raise `ValidationError`.

#### `RuleQuery.schema`

```python
def schema(self): ...
```

List each allowed field with its label, type, comparisons, choices and units for a filter editor.

#### `RuleQuery.compile`

```python
def compile(self, rules, **context): ...
```

Each rule contains `field`, `lookup` and `value`. Invalid rules raise `ValidationError`. A query can
contain up to 100 conditions and groups in total, nested at most eight levels deep.

### `RuleQueryWidget`

[`from django_rules_engine.widgets import RuleQueryWidget`](https://github.com/ArchiveBox/django-rules-engine/blob/main/django_rules_engine/widgets.py#L11)

```python
class RuleQueryWidget(forms.HiddenInput):
    def __init__(self, rules, attrs=None): ...

    def render(self, name, value, attrs=None, renderer=None): ...
```

Attach this widget to a form’s JSON field and pass it the same [`RuleQuery`](#rulequery) used for validation.

Django renders the editor using the allowed fields. As users change filters, the browser updates a
hidden input with the rules. Include `{{ form.media }}` to load the editor.
