"""Write Odoo data modules (XML records + function calls, no Python) for demo data.

Copy this file next to a demo's build_module.py and import it there. The zip it writes is
imported with Apps > Import Module, both on the local demo database and on SaaS, so the
local instance always shows exactly what will be exported.

    from odoo_datamodule import DataModule, Ref, Eval, Refs, week_clock

    at = week_clock('2026-11-23', 'Europe/Brussels')     # at(day_offset, hour, minute) -> UTC text
    m = DataModule('demo_<slug>', '<Demo title>', depends=['<app>', ...])
    m.record('vendor', 'res.partner', name='Wood Corner', supplier_rank=1)
    m.record('po', 'purchase.order', partner_id=Ref('vendor'))
    m.function('purchase.order', 'button_confirm', Eval("[ref('po')]"))
    m.write('export')                                    # export/demo_<slug>/ + .zip

DataModule methods:
    record(xmlid, model, context=None, **fields)
                       one <record>; returns xmlid, so it can be reused in Ref() and in the
                       IDs of child records. context is the XML context text, for example
                       "{'inventory_mode': True}". An xmlid with a dot updates another
                       module's record.
    function(model, method, *args, context=None)
                       call model.method(*args) at import. Each arg is an Eval or a plain value.
    comment(text)      an XML comment, to mark why a group of records exists.
    write(out_dir)     write the module folder and the zip; return the zip path.

Field values:
    str, int, float    written as text
    datetime, date     written as '%Y-%m-%d %H:%M:%S' / '%Y-%m-%d' (Odoo rejects microseconds)
    bool, None         eval="True" / "False"
    Ref('xmlid')       a many2one (ref="...")
    Refs([...])        a many2many set: [Command.set([ref(...), ...])]
    Eval('expr', model=None)
                       a Python expression evaluated at import. ref(), Command, datetime,
                       timedelta and relativedelta are available. obj() is only available
                       when model is given: obj() is env[model].browse.

Helpers:
    refs([...])        the text "[ref('a'), ref('b')]", for an Eval that passes record ids to
                       function(): m.function('sale.order', 'action_confirm', Eval(refs(ids)))
    week_clock(monday=None, tz='UTC')
                       returns at(day_offset, hour, minute=0). monday defaults to $WEEK, then
                       to next Monday. at.monday is the Monday date.

Checks at build time (they fail the build, not the SaaS import):
    res.users login    must be an email address. SaaS refuses other logins with "Login must be
                       a valid email address", and a local import can't catch it.
"""
from __future__ import annotations

import os
import re
import shutil
import zipfile
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr
from zoneinfo import ZoneInfo


EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def odoo_text(v):
    """Text Odoo accepts for a date or datetime: no microseconds, no time zone."""
    if isinstance(v, datetime):
        return v.strftime('%Y-%m-%d %H:%M:%S')
    if isinstance(v, date):
        return v.isoformat()
    return v


def _plain(v):
    """Function arguments: dates and datetimes as text, also inside dicts, lists and tuples."""
    if isinstance(v, dict):
        return {k: _plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return type(v)(_plain(x) for x in v)
    return odoo_text(v)


@dataclass(frozen=True)
class Ref:
    xmlid: str


@dataclass(frozen=True)
class Eval:
    expr: str
    model: str | None = None


@dataclass(frozen=True)
class Refs:
    xmlids: tuple

    def __init__(self, xmlids):
        object.__setattr__(self, 'xmlids', tuple(xmlids))

    @property
    def expr(self):
        return '[Command.set([' + ', '.join(f"ref('{x}')" for x in self.xmlids) + '])]'


def refs(xmlids):
    """Python list expression of record ids, for function arguments: "[ref('a'), ref('b')]"."""
    return '[' + ', '.join(f"ref('{x}')" for x in xmlids) + ']'


def next_monday(today: date | None = None) -> date:
    today = today or date.today()
    return today + timedelta(days=7 - today.weekday())


def week_clock(monday: str | date | None = None, tz: str = 'UTC'):
    """Return at(day_offset, hour, minute=0): local wall-clock time in the demo week, as the
    naive UTC text Odoo stores. monday defaults to $WEEK, then to next Monday."""
    monday = monday or os.environ.get('WEEK') or next_monday()
    if isinstance(monday, str):
        monday = date.fromisoformat(monday)
    zone = ZoneInfo(tz)

    def at(day_offset: int, hour: int, minute: int = 0) -> str:
        local = datetime.combine(monday + timedelta(days=day_offset), time(hour, minute), zone)
        return local.astimezone(ZoneInfo('UTC')).strftime('%Y-%m-%d %H:%M:%S')

    at.monday = monday
    return at


class DataModule:
    def __init__(self, technical_name, name, depends, summary='', noupdate=False,
                 version='1.0', author='Odoo Technical Writing Team', license='OPL-1'):
        assert technical_name.isidentifier() and technical_name == technical_name.lower(), technical_name
        self.technical_name = technical_name
        self.name = name
        self.depends = list(depends)
        self.summary = summary
        self.noupdate = noupdate
        # '1.0' is adapted to the target's series at import (e.g. 20.0.1.0), so the same zip
        # imports on any version. A full version like '20.0.1.0' is refused on another series.
        self.version = version
        self.author = author
        self.license = license
        self._nodes = []
        self._ids = set()

    # -- building ----------------------------------------------------------------------
    def record(self, xmlid, model, context=None, **fields):
        """Create (or, for an xmlid of another module, update) one record."""
        if '.' not in xmlid:
            assert xmlid not in self._ids, f'duplicate xmlid {xmlid}'
            self._ids.add(xmlid)
        login = fields.get('login')
        if model == 'res.users' and isinstance(login, str) and not EMAIL_RE.match(login):
            raise ValueError(f'{xmlid}: login {login!r} is not an email address. SaaS refuses it '
                             '("Login must be a valid email address"). Use the email as the login.')
        lines = [self._field(k, v) for k, v in fields.items()]
        ctx = f' context={quoteattr(context)}' if context else ''
        self._nodes.append('\n'.join([f'    <record id="{xmlid}" model="{model}"{ctx}>', *lines, '    </record>']))
        return xmlid

    def function(self, model, method, *args, context=None):
        """Call model.method(*args) at import. Each arg is an Eval or a plain value."""
        vals = []
        for a in args:
            if isinstance(a, Eval):
                m = f' model="{a.model}"' if a.model else ''
                vals.append(f'        <value{m} eval={quoteattr(a.expr)}/>')
            else:
                vals.append(f'        <value eval={quoteattr(repr(_plain(a)))}/>')
        ctx = f' context={quoteattr(context)}' if context else ''
        self._nodes.append('\n'.join([f'    <function model="{model}" name="{method}"{ctx}>', *vals, '    </function>']))

    def comment(self, text):
        self._nodes.append(f'    <!-- {escape(text).replace("--", "- -")} -->')

    @staticmethod
    def _field(name, v):
        if isinstance(v, Ref):
            return f'        <field name="{name}" ref="{v.xmlid}"/>'
        if isinstance(v, Refs):
            return f'        <field name="{name}" eval={quoteattr(v.expr)}/>'
        if isinstance(v, Eval):
            m = f' model="{v.model}"' if v.model else ''
            return f'        <field name="{name}"{m} eval={quoteattr(v.expr)}/>'
        if isinstance(v, bool) or v is None:
            return f'        <field name="{name}" eval="{bool(v)}"/>'
        return f'        <field name="{name}">{escape(str(odoo_text(v)))}</field>'

    # -- output ------------------------------------------------------------------------
    def xml(self):
        nu = ' noupdate="1"' if self.noupdate else ''
        return f'<?xml version="1.0" encoding="utf-8"?>\n<odoo{nu}>\n' + '\n\n'.join(self._nodes) + '\n</odoo>\n'

    def manifest(self):
        return (
            '{\n'
            f'    "name": {self.name!r},\n'
            f'    "version": {self.version!r},\n'
            '    "category": "Demo",\n'
            f'    "summary": {self.summary!r},\n'
            f'    "author": {self.author!r},\n'
            f'    "depends": {self.depends!r},\n'
            '    "data": ["data/demo_records.xml"],\n'
            f'    "license": {self.license!r},\n'
            '}\n'
        )

    def write(self, out_dir='export'):
        """Write <out_dir>/<technical_name>/ and <out_dir>/<technical_name>.zip; return the zip path."""
        root = Path(out_dir).resolve()
        target = root / self.technical_name
        shutil.rmtree(target, ignore_errors=True)
        (target / 'data').mkdir(parents=True)
        (target / '__manifest__.py').write_text(self.manifest())
        (target / '__init__.py').write_text('')
        (target / 'data' / 'demo_records.xml').write_text(self.xml())
        archive = root / f'{self.technical_name}.zip'
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
            for path in sorted(target.rglob('*')):
                if path.is_file():
                    z.write(path, path.relative_to(root))
        print(f'{archive} ({len(self._ids)} records)')
        return archive
