import pytest
from django.contrib.auth.models import Group, Permission, User
from django.core.exceptions import ValidationError
from django.db.models import Q

from django_rules_engine import RuleQuery, model_fields


@pytest.mark.django_db
def test_nested_groups():
    rules = RuleQuery(Permission, fields=["codename", "content_type__model"])
    users = {"field": "content_type__model", "lookup": "exact", "value": "user"}
    edit = {"field": "codename", "lookup": "istartswith", "value": "change_"}
    view = {"field": "codename", "lookup": "istartswith", "value": "view_"}
    actions = {"op": "OR", "rules": [view, edit]}
    query = rules.compile({"op": "AND", "rules": [users, actions]})
    assert list(Permission.objects.filter(query).values_list("codename", flat=True)) == ["change_user", "view_user"]
    remaining = rules.compile({"op": "AND", "rules": [users, {"op": "NOT", "rules": [actions]}]})
    assert list(Permission.objects.filter(remaining).values_list("codename", flat=True)) == ["add_user", "delete_user"]


@pytest.mark.django_db
def test_many_to_many():
    group = Group.objects.create(name="Editors")
    group.permissions.add(*Permission.objects.filter(codename__in=["change_user", "view_user"]))
    rules = RuleQuery(Group, fields=["permissions__codename"])
    changes = {"field": "permissions__codename", "lookup": "exact", "value": "change_user"}
    views = dict(changes, value="view_user")
    # A single join cannot satisfy both conditions on different permissions.
    assert Group.objects.get(rules.compile({"op": "AND", "rules": [changes, views]})) == group
    matching = dict(changes, lookup="iendswith", value="_user")
    assert list(Group.objects.filter(rules.compile(matching))) == [group]
    assert not Group.objects.filter(rules.compile(dict(changes, lookup="not_exact"))).exists()


@pytest.mark.django_db
def test_typed_values():
    permission = Permission.objects.get(codename="change_user")
    rules = RuleQuery(Permission, fields=["id", "content_type"])
    ids = {"field": "id", "lookup": "in", "value": [str(permission.pk)]}
    assert Permission.objects.get(rules.compile(ids)) == permission
    assert not Permission.objects.filter(rules.compile(dict(ids, lookup="not_in")), pk=permission.pk).exists()
    assert rules.specs["content_type"]["related_model"] == "contenttypes.contenttype"
    assert rules.compile({"field": "content_type", "lookup": "exact", "value": str(permission.content_type_id)}) == Q(
        content_type__exact=permission.content_type_id
    )


def test_user_fields():
    rules = RuleQuery(User, fields=["is_staff", "last_login"])
    assert rules.compile({"field": "is_staff", "lookup": "exact", "value": "False"}) == Q(is_staff__exact=False)
    present = {"field": "last_login", "lookup": "present"}
    assert rules.compile({"op": "NOT", "rules": [present]}) == Q(last_login__isnull=True)
    with pytest.raises(ValidationError, match="valid number of days"):
        rules.compile({"field": "last_login", "lookup": "past_days", "value": -1})


@pytest.mark.parametrize(
    "node",
    [
        {"field": "content_type", "lookup": "exact", "value": 1},
        {"field": "content_type__app_label", "lookup": "exact", "value": "auth"},
        {"field": "content_type__model", "lookup": "regex", "value": "user"},
        {"field": "content_type__model", "lookup": "icontains", "value": ""},
        {"field": "content_type__model", "lookup": "in", "value": ["user"] * 101},
        {"op": "AND", "rules": []},
        {"op": "NOT", "rules": [{}, {}]},
        {"op": [], "rules": [{}]},
        {"field": [], "lookup": "exact", "value": 1},
    ],
)
def test_invalid_rules(node):
    rules = RuleQuery(Permission, fields=["content_type__model"])
    assert set(rules.specs) == {"content_type__model"}
    with pytest.raises(ValidationError):
        rules.compile(node)


def test_rule_limits():
    rules = RuleQuery(Permission, fields=["codename"])
    leaf = {"field": "codename", "lookup": "exact", "value": "view_user"}
    nested = repeated = leaf
    for _ in range(8):
        nested = {"op": "NOT", "rules": [nested]}
    assert rules.compile(nested) == rules.compile(leaf)
    with pytest.raises(ValidationError, match="8 nested groups"):
        rules.compile({"op": "NOT", "rules": [nested]})
    for _ in range(6):
        repeated = {"op": "AND", "rules": [repeated, repeated]}
    with pytest.raises(ValidationError, match="100 rules"):
        rules.compile(repeated)


def test_discover_related_fields():
    fields = model_fields(
        Group,
        "__all__",
        exclude={"name"},
        related_apps={"auth"},
        related_fields={"contenttypes.contenttype": ("model",)},
        max_depth=1,
    )
    assert "name" not in fields and "permissions__name" not in fields
    assert fields["permissions__codename"] == (Permission._meta.get_field("codename"), True)
    assert "permissions__group" not in fields
    assert "permissions__content_type__model" in fields
    assert "permissions__content_type__app_label" not in fields
