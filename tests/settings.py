from os import environ
from secrets import token_urlsafe

SECRET_KEY = token_urlsafe()
INSTALLED_APPS = ["django.contrib.auth", "django.contrib.contenttypes", "django.contrib.staticfiles", "projects", "django_rules_engine"]
STATIC_URL = "/static/"
ROOT_URLCONF = "urls"
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True}]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
if environ.get("RULE_QUERY_TEST_POSTGRES"):
    DATABASES["default"] = {"ENGINE": "django.db.backends.postgresql", "NAME": environ["RULE_QUERY_TEST_POSTGRES"]}
