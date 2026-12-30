#!/usr/bin/env bash
# Run under xvfb-run with the installed wheel.
set -euo pipefail
out=$(realpath "$1")
projects=$(realpath "$(dirname "$0")/../tests/projects")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
django-admin startproject library
cd library
cp -r "$projects" .
echo 'INSTALLED_APPS += ["projects"]' >> library/settings.py
uv run python manage.py migrate --run-syncdb --no-input -v 0
# GitHub's repository API supplies language and license.spdx_id. Keep the
# values here so the shell demo works offline and CI needs no GitHub token.
uv run python manage.py shell -v 0 <<'PYTHON'
from projects.models import Project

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
PYTHON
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

xterm -u8 +lc -fa 'DejaVu Sans Mono' -fs 13 -geometry 82x15 -b 20 \
    -fg '#e2e8f0' -bg '#101923' -xrm 'XTerm*color10: #75d8a6' \
    -xrm 'XTerm*color14: #63d7ed' -xrm 'XTerm*color3: #f5cc72' \
    -e script -qefc "bash --rcfile $work/bashrc -i" "$work/terminal.log" &
term=$!
window=$(xdotool search --sync --onlyvisible --pid "$term" | head -1)
xdotool windowfocus "$window"
send 'uv run python manage.py shell -v 0'
wait_for '>>>'
send 'from projects.models import Project'
send 'from django_rule_query import RuleQuery'
send 'rules = RuleQuery(Project, fields=["language", "license"])'
send 'python = {"field": "language", "lookup": "exact", "value": "Python"}'
send 'query = rules.compile(python)'
send 'query'
send 'projects = Project.objects.filter(query)'
send 'list(projects.values_list("name", flat=True))'
wait_for "['Django', 'FastAPI', 'Flask', 'Requests']"
import -window "$window" "$out/python.png"
xdotool windowsize --sync --usehints "$window" 82 8
xdotool key ctrl+l
send 'mit = {"field": "license", "lookup": "exact", "value": "MIT"}'
send 'apache = {"field": "license", "lookup": "exact", "value": "Apache-2.0"}'
send 'licenses = {"op": "OR", "rules": [mit, apache]}'
send 'query = rules.compile({"op": "AND", "rules": [python, licenses]})'
send 'projects = Project.objects.filter(query)'
send 'list(projects.values_list("name", flat=True))'
wait_for "['FastAPI', 'Requests']"
import -window "$window" "$out/licenses.png"
xdotool key ctrl+l
send 'remaining = {"op": "NOT", "rules": [licenses]}'
send 'query = rules.compile({"op": "AND", "rules": [python, remaining]})'
send 'projects = Project.objects.filter(query)'
send 'list(projects.values_list("name", "license"))'
wait_for "[('Django', 'BSD-3-Clause'), ('Flask', 'BSD-3-Clause')]"
import -window "$window" "$out/remaining.png"
send 'exit()'
send 'exit'
wait "$term"
