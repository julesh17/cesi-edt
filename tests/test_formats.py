"""Tests hors ligne des formats, de la gestion et des flux publics."""
import asyncio
from types import SimpleNamespace
import pytest
from test_ics_subgroups import import_app, event, request, FakeSupabase


def test_promo_formats():
    m = import_app()
    assert m.promo_keys({}) == ['p1', 'p2']
    assert m.edt_sheets(['EDT P1','Facturation P1']) == ['EDT P1']
    assert m.edt_sheets(['EDT P3','EDT P1','EDT P2']) == ['EDT P1','EDT P2','EDT P3']
    for sheets in ([], ['EDT P2'], ['EDT P1','EDT P3'], ['EDT P1','EDT P4']):
        with pytest.raises(m.HTTPException):
            m.edt_sheets(sheets)


def test_p3_and_single_promo():
    m = import_app()
    row = dict(promo_count=3, events_p3=[event('Atelier P3',['G 1'])])
    m.supabase = FakeSupabase(row)
    for path in ('/ics/test-promo/p3-g1.ics','/ics/test-promo/p3.ics',
                 '/ics/test-promo/enseignant.ics?teacher=Formateur','/api/events/test-promo/p3'):
        assert 'Atelier P3' in request(m.app,path).text
    assert len(request(m.app,'/api/ics-subgroups/test-promo').json()) == 3
    row['promo_count'] = 1
    assert list(request(m.app,'/api/ics-subgroups/test-promo').json()) == ['p1']
    assert request(m.app,'/ics/test-promo/p2.ics').status_code == 404
    assert request(m.app,'/api/events/test-promo/p3').status_code == 404


def test_opus():
    m = import_app()
    assert len(m.parse_opus_targets('Groupe session complète')) == 3
    target = m.parse_opus_targets('Promo 3 Groupe 1')[0]
    ev = event('Atelier',['G 1'])
    room = dict(target,start=m.parse_iso_datetime(ev['start']),end=m.parse_iso_datetime(ev['end']),room='A11')
    data = m.inject_rooms_into_events([ev],[],[room],[ev])
    assert data['matched_events']==1 and data['events_p3'][0]['room']=='A11'
    assert not data['events_p1'][0].get('room')


class Table:
    def __init__(self, rows):
        self.rows = rows
        self.conditions = {}
        self.action = 'select'

    def limit(self, n):
        return self

    def select(self, fields):
        return self

    def eq(self, field, value):
        self.conditions[field] = value
        return self

    def update(self, payload):
        self.action, self.payload = 'update', payload
        return self

    def delete(self):
        self.action = 'delete'
        return self

    def upsert(self, payload):
        if payload not in self.rows:
            self.rows.append(payload)
        return self

    def execute(self):
        found = [r for r in self.rows if all(r.get(k)==v for k,v in self.conditions.items())]
        for r in found:
            if self.action=='update':
                r.update(self.payload)
            if self.action=='delete':
                self.rows.remove(r)
        return SimpleNamespace(data=found)


def test_manage():
    m = import_app()
    row = dict(creator='alice',name='CPI',slug='stable')
    db = dict(plannings=[row],planning_favorites=[])
    m.supabase = SimpleNamespace(table=lambda key:Table(db[key]))
    def manage(action,user='alice',**form):
        async def values():
            return form
        req = SimpleNamespace(session={'user':user},form=values)
        return asyncio.run(m.manage('stable',action,req))
    manage('favorite')
    manage('favorite','bob')
    manage('unfavorite','bob')
    assert db['planning_favorites']==[dict(username='alice',slug='stable')]
    with pytest.raises(m.HTTPException) as error:
        manage('archive', None)
    assert error.value.status_code == 401
    # Bob gère la promotion créée par Alice, sans devenir son créateur.
    manage('archive','bob')
    assert row['archived']
    manage('restore','bob')
    assert not row['archived']
    manage('edit','bob',promo_name='A2',school_year='2027',slots_per_day='6',analytical_code='A72',manager_name='Jules')
    assert row['slug']=='stable' and row['name']=='A2' and row['slots_per_day']==6
    assert row['creator']=='alice'
    with pytest.raises(m.HTTPException):
        manage('delete','bob',confirmation='CPI')
    manage('delete','bob',confirmation='A2')
    assert not db['plannings']
