# Skeleton of check_story.py (run inside `odoo-bin shell`). It tests each line of the brief's
# checks on the imported records. For an on-camera step, it plays the step server-side, prints
# what the viewer would see, checks the expected result, and rolls everything back at the end.
# Replace the <...> parts.
#
#   cd ~/Documents/odoo/odoo && [WEEK=<monday>] ../.venv-odoo/bin/python odoo-bin shell \
#       -d demo_<slug> --addons-path=addons,../enterprise --no-http --log-level=error < <demo>/check_story.py
import os
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

MODULE = 'demo_<slug>'
TZ, UTC = ZoneInfo('<time zone of the demo>'), ZoneInfo('UTC')
_today = date.today()
MONDAY = date.fromisoformat(os.environ['WEEK']) if os.environ.get('WEEK') else _today + timedelta(days=7 - _today.weekday())
R = lambda xmlid: env.ref(f'{MODULE}.{xmlid}')  # a record of the demo module
results = []


def at(day, hour, minute=0):  # local time in the demo week -> naive UTC, as Odoo stores it
    return datetime.combine(MONDAY + timedelta(days=day), time(hour, minute), TZ).astimezone(UTC).replace(tzinfo=None)


def fmt(dt):  # naive UTC -> local text, as the presenter sees it
    return f'{dt.replace(tzinfo=UTC).astimezone(TZ):%a %d %H:%M}'


def check(label, ok):
    results.append((label, bool(ok)))
    print(f'  [{"OK" if ok else "FAIL"}] {label}')


print('Step <n>: <action from the checks table, or "none">')
record = R('<xmlid>')
# For an on-camera step, call the method the button, drag or drop calls (see the view), e.g.:
# record.<button_method>()
env.invalidate_all()  # read fresh values after each action
print(f'  <what the viewer sees>: {record.display_name}')
check('<expected result from the checks table>', <condition>)

env.cr.rollback()
failed = [label for label, ok in results if not ok]
print(f'\nSTORY CHECK: {len(results) - len(failed)}/{len(results)} OK' + (f' - FAILED: {failed}' if failed else ''))
print('(rolled back: the database is unchanged)')
