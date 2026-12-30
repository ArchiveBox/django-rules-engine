from django import forms
from django.shortcuts import render
from django.urls import path
from projects.models import Project

from django_rules_engine import RuleQuery
from django_rules_engine.widgets import RuleQueryWidget

rules = RuleQuery(Project, fields=["language", "license"])


class ProjectForm(forms.Form):
    filters = forms.JSONField(widget=RuleQueryWidget(rules), required=False)

    def clean_filters(self):
        value = self.cleaned_data["filters"]
        return rules.compile(value) if value else None


def projects(request):
    form = ProjectForm(request.GET or None)
    matches = Project.objects.all()
    if form.is_valid() and form.cleaned_data["filters"]:
        matches = matches.filter(form.cleaned_data["filters"])
    return render(request, "projects.html", {"form": form, "matches": matches})


urlpatterns = [path("", projects)]
