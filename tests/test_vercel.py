"""Lancer l'entrée Vercel dans un processus neuf, avec le SDK réel et HTTP simulé."""
import os
import subprocess
import sys
from pathlib import Path

def test_vercel_without_new_variables():
    env=dict(os.environ, VERCEL="1")
    for key in ("SUPABASE_URL","SUPABASE_ANON_KEY","SUPABASE_PUBLISHABLE_KEY",
                "SUPABASE_SERVICE_ROLE_KEY","SESSION_SECRET"):
        env.pop(key,None)
    subprocess.run([sys.executable, "-c", """
from api import main
from fastapi.testclient import TestClient
from unittest.mock import patch
from httpx import Response
assert main.database_client()
assert main.SESSION_KEY != main.PUBLIC_KEY
legacy = True
def simulate(client, request, **kwargs):
    path=request.url.path.split('/')[-1]
    if path=='users':
        return Response(200,json=[{'username':'test'}],request=request)
    if path=='planning_favorites':
        assert not legacy
        return Response(200,json=[],request=request)
    assert path=='plannings',path
    cols=request.url.params['select'].split(',')
    if legacy and main.NEW_FIELDS.intersection(cols):
        return Response(400,json=dict(code='42703',message='column does not exist',details=None,hint=None),request=request)
    row=dict(slug='test',name='EDT',year='2026',creator='test',events_p1=[],events_p2=[],
             events_p3=[],slots_per_day=6,promo_count=3,maquette_data=[],teachers_data=[])
    return Response(200,json=[{k:row.get(k) for k in cols}],request=request)
with TestClient(main.app,base_url='https://testserver') as c:
    assert c.get('/login').status_code==200
    with patch('httpx.HTTPTransport.handle_request',autospec=True,side_effect=simulate):
        for legacy in (True,False):
            r=c.post('/login',data={'username':'test','password':'sample'})
            assert r.status_code==200 and 'EDT' in r.text
            assert ('Mode historique' in r.text)==legacy
            for path in ['/calendrier/test','/api/planner-data/test','/api/dashboard-data/test',
                         '/api/events/test/p1','/ics/test/p2.ics','/api/ics-subgroups/test']:
                resp=c.get(path)
                assert resp.status_code==200,(path,resp.text[:100])
            assert c.get('/ics/test/p3.ics').status_code==(404 if legacy else 200)
"""],env=env,cwd=Path(__file__).resolve().parents[1],check=True)
