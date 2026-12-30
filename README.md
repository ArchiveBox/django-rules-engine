# django-rule-query

[![Tests](https://github.com/ArchiveBox/django-rule-query/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/ArchiveBox/django-rule-query/actions/workflows/tests.yml)
![Django 5.2+](https://img.shields.io/badge/Django-5.2%2B-0C4B33?logo=django&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-306998?logo=python&logoColor=white)

🔎 Turn saved filter rules into Django database queries. Use `RuleQuery` when people can combine conditions in a search form or save filters for later. You choose which fields they can search.

![The Django shell filters projects by programming language](docs/images/python.png)

1. **Install**

   ```sh
   uv add git+https://github.com/ArchiveBox/django-rule-query.git
   ```

2. **`views.py` · [model fields](tests/projects/models.py)**

   ```python
   from projects.models import Project
   from django_rule_query import RuleQuery

   rules = RuleQuery(Project, fields=["language", "license"])
   ```

3. **`views.py` · filter a queryset**

   ```python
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

![FastAPI and Requests match the language and license rules](docs/images/licenses.png)

`AND` requires both conditions, `OR` accepts either, and `NOT` reverses a condition or group. Rules can contain up to 100 conditions and groups in total, with up to eight nested groups.

![The remaining Python projects and their license identifiers](docs/images/remaining.png)

[Django Q objects](https://docs.djangoproject.com/en/5.2/topics/db/queries/#complex-lookups-with-q-objects) · [ArchiveBox smart folders](https://github.com/ArchiveBox/ArchiveBox/blob/dev/archivebox/core/smart_folders.py) · django-filter ([PyPI](https://pypi.org/project/django-filter/), [GitHub](https://github.com/carltongibson/django-filter))
