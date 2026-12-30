from django.db import models


class Project(models.Model):
    name = models.CharField(max_length=80)
    language = models.CharField(max_length=32)
    license = models.CharField(max_length=32)

    class Meta:
        ordering = ("name",)
