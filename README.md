# django-rule-query

[![Tests](https://github.com/ArchiveBox/django-rule-query/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/ArchiveBox/django-rule-query/actions/workflows/tests.yml)
![Django 5.2+](https://img.shields.io/badge/Django-5.2%2B-0C4B33?logo=django&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-306998?logo=python&logoColor=white)

🔎 Turn nested rules into a Django `Q` object. Choose the fields a rule can use, including specific paths through related models.

![Django shell finding all four permissions for the user model](docs/images/permissions.png)

```sh
uv add git+https://github.com/ArchiveBox/django-rule-query.git
```

```mermaid
flowchart LR
    A["User model"] --> C{"AND"}
    B["View or change"] --> C
    C --> D["Django Q object"] --> E["Matching permissions"]
```

For example, filter permissions by the model they apply to and the actions they allow.

```python
from django.contrib.auth.models import Permission
from django_rule_query import RuleQuery

rules = RuleQuery(Permission, fields=["codename", "content_type__model"])
users = {"field": "content_type__model", "lookup": "exact", "value": "user"}
edit = {"field": "codename", "lookup": "istartswith", "value": "change_"}
view = {"field": "codename", "lookup": "istartswith", "value": "view_"}
actions = {"op": "OR", "rules": [view, edit]}

query = rules.compile({"op": "AND", "rules": [users, actions]})
permissions = Permission.objects.filter(query)
```

![Nested AND and OR rules selecting only the change and view permissions](docs/images/actions.png)

Use `rules.schema()` to list each field’s label, type, choices, units and supported comparisons. The model field validates the values. Invalid rules raise Django’s `ValidationError`.

`AND` and `OR` accept one or two members. `NOT` accepts one. A rule tree can contain up to 100 nodes and eight nested groups. Conditions across many-to-many relationships use `EXISTS` so each matching object appears once.
