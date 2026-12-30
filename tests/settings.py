from os import environ
from secrets import token_urlsafe

SECRET_KEY = token_urlsafe()
INSTALLED_APPS = ["django.contrib.auth", "django.contrib.contenttypes"]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
if environ.get("RULE_QUERY_TEST_POSTGRES"):
    DATABASES["default"] = {"ENGINE": "django.db.backends.postgresql", "NAME": environ["RULE_QUERY_TEST_POSTGRES"]}
