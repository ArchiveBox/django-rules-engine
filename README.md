# django-rule-query

[![Tests](https://github.com/ArchiveBox/django-rule-query/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/ArchiveBox/django-rule-query/actions/workflows/tests.yml)
![Django 5.2+](https://img.shields.io/badge/Django-5.2%2B-0C4B33?logo=django&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-306998?logo=python&logoColor=white)

🔎 An administrator reviewing access to user accounts wants to see which permissions let someone view or edit a user. Django stores each permission as a database record. A new project starts with four actions for users.

![Django shell finding all four permissions for the user model](docs/images/permissions.png)

For a fixed report, write the conditions directly in Django’s `filter()`. If administrators can build and save their own reports, the conditions change at runtime. `RuleQuery` reads those saved rules as Python dictionaries, checks them against the fields you choose and builds a Django `Q` object, a condition you can pass to `filter()`.

```sh
uv add git+https://github.com/ArchiveBox/django-rule-query.git
```

```mermaid
flowchart LR
    A["User model"] --> C{"AND"}
    B["View or change"] --> C
    C --> D["Django Q object"] --> E["Matching permissions"]
```

Run `uv run python manage.py shell` in a Django project with its built-in permission tables set up. Each rule names a field, a comparison (`lookup`) and a value. Here `content_type__model` follows a link from a permission to the type of record it applies to. The permission’s `codename` identifies the action, such as `change_user`.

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
list(permissions.values_list("name", flat=True))
```

![Nested AND and OR rules selecting only the change and view permissions](docs/images/actions.png)

To review the permissions left over, wrap the actions in `NOT` and keep the user condition. That leaves the permissions to add and delete accounts.

![Negating view and change leaves Can add user and Can delete user](docs/images/remaining.png)

Use `rules.schema()` to list each field’s label, type, choices, units and supported comparisons. Invalid rules raise Django’s `ValidationError`. Apply the condition to records the current user may see.

`AND` and `OR` accept one or two members. `NOT` accepts one. A rule tree can contain up to 100 conditions and groups in total, with up to eight nested groups. When several related records match, the result still includes each parent record once.

[Django’s guide to Q objects](https://docs.djangoproject.com/en/5.2/topics/db/queries/#complex-lookups-with-q-objects) explains how conditions combine, while [django-filter on PyPI](https://pypi.org/project/django-filter/) ([GitHub](https://github.com/carltongibson/django-filter)) shows how to offer a fixed set of filters in a form. [ArchiveBox’s smart folders](https://github.com/ArchiveBox/ArchiveBox/blob/dev/archivebox/core/smart_folders.py) use saved rules to decide which web pages belong in each folder.
