# django-rules-engine

[![Tests](https://github.com/ArchiveBox/django-rules-engine/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/ArchiveBox/django-rules-engine/actions/workflows/tests.yml)
![Django 5.2+](https://img.shields.io/badge/Django-5.2%2B-0C4B33?logo=django&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-306998?logo=python&logoColor=white)

🔎 Let people combine filters in a Django form and save them for later. Choose searchable fields on your model. The editor offers comparisons for each field type, and `RuleQuery` validates the rules before filtering records.

![Nested filters for programming language and license](https://raw.githubusercontent.com/ArchiveBox/django-rules-engine/main/docs/images/rules.png)

![The Django shell filters projects by programming language](https://raw.githubusercontent.com/ArchiveBox/django-rules-engine/main/docs/images/python.png)

1. **Install**

   ```sh
   uv add git+https://github.com/ArchiveBox/django-rules-engine.git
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
       filters = forms.JSONField(widget=RuleQueryWidget(rules))

       def clean_filters(self):
           return rules.compile(self.cleaned_data["filters"])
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

   form = SearchForm(request.GET)
   if form.is_valid():
       matches = Project.objects.filter(form.cleaned_data["filters"])
   ```

<img src="https://raw.githubusercontent.com/ArchiveBox/django-rules-engine/main/docs/images/mobile.png" width="340" alt="Negated group of license filters on a phone">

7. **`views.py` · apply saved rules directly**

   ```python
   from .forms import rules

   language = {"field": "language", "lookup": "exact", "value": "Python"}
   licenses = {"field": "license", "lookup": "in", "value": ["MIT", "Apache-2.0"]}
   condition = rules.compile({"op": "AND", "rules": [language, licenses]})
   matches = Project.objects.filter(condition)
   ```

```mermaid
flowchart LR
    A["Filter rules"] --> C["Validate fields and values"]
    B["Allowed fields"] --> C
    C --> D["Django Q object"] --> E["Matching records"]
```

- `rules.compile()` validates the rule and returns a Django `Q` object, a condition for `filter()`. Invalid rules raise `ValidationError`.
- For private records, apply the filter to a queryset restricted to the current user.
- `rules.schema()` lists the available fields, types, choices, units and comparisons.

![FastAPI and Requests match the language and license rules](https://raw.githubusercontent.com/ArchiveBox/django-rules-engine/main/docs/images/licenses.png)

`AND` requires both conditions, `OR` accepts either, and `NOT` reverses a condition or group. Rules can contain up to 100 conditions and groups in total, with up to eight nested groups.

![The remaining Python projects and their license identifiers](https://raw.githubusercontent.com/ArchiveBox/django-rules-engine/main/docs/images/remaining.png)

[Django Q objects](https://docs.djangoproject.com/en/5.2/topics/db/queries/#complex-lookups-with-q-objects) · django-filter ([PyPI](https://pypi.org/project/django-filter/), [GitHub](https://github.com/carltongibson/django-filter))

## API Reference

[`window.RuleQuery`](#windowrulequery) · [`RuleQuery`](#rulequery) · [`RuleQueryWidget`](#rulequerywidget)

### `window.RuleQuery`

For a custom editor, load [rules.js](https://github.com/ArchiveBox/django-rules-engine/blob/main/django_rules_engine/static/django_rules_engine/rules.js) and
call `window.RuleQuery(root, schema, options)` with a container and a schema containing
`fields` and `operators`. The [Django widget](https://github.com/ArchiveBox/django-rules-engine/blob/main/django_rules_engine/widgets.py) sets these up
automatically for a form field.

Pass saved rules as `options.value`, then call `editor.render()`. In `options.onChange`, read
`editor.value` and write the updated rules to the form. Removing all rules returns `null`.

### `RuleQuery`

[`from django_rules_engine import RuleQuery`](https://github.com/ArchiveBox/django-rules-engine/blob/main/django_rules_engine/__init__.py#L166)

Create a `RuleQuery` for a Django model and the field names users may filter on. It reads the model’s
field types and choices to build the comparisons returned by `schema()`.

When a form is submitted or a saved rule is reopened, call `compile(rules)` with a condition or
group. It returns a Django `Q` object for `queryset.filter()` or raises `ValidationError`. Your app
controls which records are visible and where to save the rules.

`RuleQuery(model, fields)`

### `RuleQueryWidget`

[`from django_rules_engine.widgets import RuleQueryWidget`](https://github.com/ArchiveBox/django-rules-engine/blob/main/django_rules_engine/widgets.py#L11)

Attach this widget to a form’s JSON field and pass it the same [`RuleQuery`](#rulequery) used for validation.

Django renders the editor using the allowed fields. As users change filters, the browser updates a
hidden input with the rules. Include `{{ form.media }}` to load the editor.

`RuleQueryWidget(rules, attrs=None)`
