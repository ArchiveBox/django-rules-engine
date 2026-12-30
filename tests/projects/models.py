from django.db import models


class Project(models.Model):
    name = models.CharField(max_length=80)
    language = models.CharField(max_length=32)
    license = models.CharField(max_length=32)

    class Meta:
        ordering = ("name",)


def load_projects():
    # GitHub's repository API supplies language and license.spdx_id. Keep the
    # values here so the shell demo works offline and CI needs no GitHub token.
    Project.objects.bulk_create(
        Project(name=name, language=language, license=license)
        for name, language, license in [
            ("Django", "Python", "BSD-3-Clause"),  # django/django
            ("Flask", "Python", "BSD-3-Clause"),  # pallets/flask
            ("FastAPI", "Python", "MIT"),  # fastapi/fastapi
            ("Requests", "Python", "Apache-2.0"),  # psf/requests
            ("Express", "JavaScript", "MIT"),  # expressjs/express
        ]
    )
