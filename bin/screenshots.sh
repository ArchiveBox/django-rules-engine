#!/usr/bin/env bash
# Run under xvfb-run with the installed wheel.
set -euo pipefail
out=$(realpath "$1")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
django-admin startproject library
cd library
uv run python manage.py migrate --no-input -v 0
cat > "$work/bashrc" <<'RC'
PS1='\[\e[1;36m\]\W \[\e[1;32m\]$\[\e[0m\] '
export PYTHON_BASIC_REPL=1
RC

send() {
    xdotool type --delay 1 -- "$1"
    xdotool key Return
}

wait_for() {
    until grep -aqF "$1" "$work/terminal.log"; do
        if ! kill -0 "$term" 2>/dev/null || grep -aq Traceback "$work/terminal.log"; then
            cat "$work/terminal.log"
            exit 1
        fi
        sleep 0.05
    done
}

xterm -u8 +lc -fa 'DejaVu Sans Mono' -fs 13 -geometry 82x14 -b 20 \
    -fg '#e2e8f0' -bg '#101923' -xrm 'XTerm*color10: #75d8a6' \
    -xrm 'XTerm*color14: #63d7ed' -xrm 'XTerm*color3: #f5cc72' \
    -e script -qefc "bash --rcfile $work/bashrc -i" "$work/terminal.log" &
term=$!
window=$(xdotool search --sync --onlyvisible --pid "$term" | head -1)
xdotool windowfocus "$window"
send 'uv run python manage.py shell -v 0'
wait_for '>>>'
send 'from django_rule_query import RuleQuery'
send 'rules = RuleQuery(Permission, fields=["codename", "content_type__model"])'
send 'users = {"field": "content_type__model", "lookup": "exact", "value": "user"}'
send 'query = rules.compile(users)'
send 'query'
send 'permissions = Permission.objects.filter(query)'
send 'list(permissions.values_list("name", flat=True))'
wait_for 'Can view user'
import -window "$window" "$out/permissions.png"
xdotool windowsize --sync --usehints "$window" 82 8
xdotool key ctrl+l
send 'edit = {"field": "codename", "lookup": "istartswith", "value": "change_"}'
send 'view = {"field": "codename", "lookup": "istartswith", "value": "view_"}'
send 'actions = {"op": "OR", "rules": [view, edit]}'
send 'query = rules.compile({"op": "AND", "rules": [users, actions]})'
send 'permissions = Permission.objects.filter(query)'
send 'list(permissions.values_list("name", flat=True))'
wait_for "['Can change user', 'Can view user']"
import -window "$window" "$out/actions.png"
xdotool key ctrl+l
send 'remaining = {"op": "NOT", "rules": [actions]}'
send 'query = rules.compile({"op": "AND", "rules": [users, remaining]})'
send 'permissions = Permission.objects.filter(query)'
send 'list(permissions.values_list("name", flat=True))'
wait_for "['Can add user', 'Can delete user']"
import -window "$window" "$out/remaining.png"
send 'exit()'
send 'exit'
wait "$term"
