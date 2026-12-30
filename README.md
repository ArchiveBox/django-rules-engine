# django-rule-query

[![Tests](https://github.com/ArchiveBox/django-rule-query/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/ArchiveBox/django-rule-query/actions/workflows/tests.yml)
![Django 5.2+](https://img.shields.io/badge/Django-5.2%2B-0C4B33?logo=django&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-306998?logo=python&logoColor=white)

🔎 A team reviewing its software dependencies needs a list of Python projects with an MIT or Apache 2.0 license. First, they narrow the list by programming language. That leaves Django, FastAPI, Flask and Requests.

![The Django shell filters projects by programming language](docs/images/python.png)

For a fixed report, write the conditions directly in Django’s `filter()`. When your users build and save their own reports, the conditions change from one report to the next. `RuleQuery` reads those rules as Python dictionaries, checks them against the fields you choose and builds a Django `Q` object, a condition you can pass to `filter()`.

```sh
uv add git+https://github.com/ArchiveBox/django-rule-query.git
```

```mermaid
flowchart LR
    A["Python"] --> C{"AND"}
    B["MIT or Apache 2.0"] --> C
    C --> D["Django Q object"] --> E["Matching projects"]
```

A Django model is a Python class that describes the records in a database table. Here the [Project model](tests/projects/models.py) stores a name, language and license. The report lets people filter by the last two fields. Each rule names a field, a comparison (`lookup`) and a value.

```python
from projects.models import Project
from django_rule_query import RuleQuery

rules = RuleQuery(Project, fields=["language", "license"])
python = {"field": "language", "lookup": "exact", "value": "Python"}
mit = {"field": "license", "lookup": "exact", "value": "MIT"}
apache = {"field": "license", "lookup": "exact", "value": "Apache-2.0"}
licenses = {"op": "OR", "rules": [mit, apache]}

query = rules.compile({"op": "AND", "rules": [python, licenses]})
projects = Project.objects.filter(query)
list(projects.values_list("name", flat=True))
```

Grouping the licenses with `OR` lets either license match. The outer `AND` keeps the language requirement in place, so Express, a JavaScript project with an MIT license, stays out of the report.

![FastAPI and Requests match the language and license rules](docs/images/licenses.png)

Wrap the license group in `NOT` to see which Python projects still need review. Django and Flask both use the BSD 3-Clause license.

![The remaining Python projects and their license identifiers](docs/images/remaining.png)

Use `rules.schema()` to list each field’s label, type, choices, units and supported comparisons. Invalid rules raise Django’s `ValidationError`. Apply the condition to records the current user may see.

`AND` and `OR` accept one or two members. `NOT` accepts one. A rule tree can contain up to 100 conditions and groups in total, with up to eight nested groups. When several related records match, the result still includes each parent record once.

[Django’s guide to Q objects](https://docs.djangoproject.com/en/5.2/topics/db/queries/#complex-lookups-with-q-objects) explains how conditions combine, while [django-filter on PyPI](https://pypi.org/project/django-filter/) ([GitHub](https://github.com/carltongibson/django-filter)) shows how to offer a fixed set of filters in a form. [ArchiveBox’s smart folders](https://github.com/ArchiveBox/ArchiveBox/blob/dev/archivebox/core/smart_folders.py) use saved rules to decide which web pages belong in each folder.
