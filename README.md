# django-rules-engine

[![Tests](https://github.com/ArchiveBox/django-rules-engine/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/ArchiveBox/django-rules-engine/actions/workflows/tests.yml)
![Django 5.2+](https://img.shields.io/badge/Django-5.2%2B-0C4B33?logo=django&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-306998?logo=python&logoColor=white)

🔎 **Let people build filters with menus and save them for later.** A rule compares a field to a value. Group rules to ask for Python projects licensed under either MIT or Apache-2.0, or exclude the entire license group with one click.

- **Pick comparisons by field type.** Match text, choose from a list, check a date range, compare numbers or look for a key in JSON.
- **Reuse a filter.** Keep the editor’s JSON in your app and apply it to current records whenever someone reopens a report.
- **Search related records.** An invoice can match two different line items and still appear once.
- **Choose what people can filter.** Your Django model supplies field types and choices. The server validates each rule against the fields you expose.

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

- **`AND`** requires both conditions. **`OR`** accepts either license.

```python
mit = {"field": "license", "lookup": "exact", "value": "MIT"}
apache = {"field": "license", "lookup": "exact", "value": "Apache-2.0"}
licenses = {"op": "OR", "rules": [mit, apache]}
selection = {"op": "AND", "rules": [python, licenses]}
matches = Project.objects.filter(rules.compile(selection))
```

![FastAPI and Requests match the language and license rules](https://raw.githubusercontent.com/ArchiveBox/django-rules-engine/main/docs/images/licenses.png)

- **`NOT`** reverses the whole group. Keep the Python rule and exclude projects matching either license.

![Django and Flask remain after excluding MIT and Apache-2.0](https://raw.githubusercontent.com/ArchiveBox/django-rules-engine/main/docs/images/remaining.png)

- **Relative dates** · A `past_days` rule on an invoice date recalculates the cutoff each time the filter runs.
- **File sizes** · Numeric fields ending in `_size` or mentioning bytes in their help text accept units such as MB and GiB.
- **Related fields** · Expose a path such as `items__product__name` to filter invoices by product. Two conditions can each match a different item on the same invoice.
- **Access** · Apply the compiled condition to a queryset of records the current user can see.

[Django Q objects](https://docs.djangoproject.com/en/5.2/topics/db/queries/#complex-lookups-with-q-objects) · django-filter ([PyPI](https://pypi.org/project/django-filter/), [GitHub](https://github.com/carltongibson/django-filter)) · [ArchiveBox query filters](https://github.com/ArchiveBox/ArchiveBox/blob/dev/archivebox/search/advanced.py)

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
controls which records are visible and where to save the JSON. Save the original rule or group and call `compile()` each time you use it.

`RuleQuery(model, fields)`

### `RuleQueryWidget`

[`from django_rules_engine.widgets import RuleQueryWidget`](https://github.com/ArchiveBox/django-rules-engine/blob/main/django_rules_engine/widgets.py#L11)

Attach this widget to a form’s JSON field and pass it the same [`RuleQuery`](#rulequery) used for validation.

Django renders the editor using the allowed fields. As users change filters, the browser updates a
hidden input with the rules. Include `{{ form.media }}` to load the editor.

`RuleQueryWidget(rules, attrs=None)`
