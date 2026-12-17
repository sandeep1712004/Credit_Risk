import pytest

def test_health_and_missing_model(client):
    health=client.get('/api/v1/health',headers={'Origin':'http://127.0.0.1:5501'})
    assert health.status_code==200
    assert health.headers['access-control-allow-origin']=='http://127.0.0.1:5501'
    response=client.get('/api/v1/health/model')
    assert response.status_code==200 and response.json()['available'] is True

def test_registration_duplicate_and_login(client):
    data={'full_name':'Casey Analyst','email':'casey@example.com','password':'a-strong-password'}
    assert client.post('/api/v1/auth/register',json=data).status_code==201
    assert client.post('/api/v1/auth/register',json=data).status_code==409
    assert client.post('/api/v1/auth/login',json={'email':data['email'],'password':'wrong-password'}).status_code==401
    assert client.post('/api/v1/auth/login',json={'email':data['email'],'password':data['password']}).status_code==200

def test_auth_profile_and_protected_routes(client,user_headers):
    assert client.get('/api/v1/auth/me').status_code==401
    me=client.get('/api/v1/users/me',headers=user_headers)
    assert me.status_code==200 and me.json()['full_name']=='Test Analyst'
    updated=client.put('/api/v1/users/me',headers=user_headers,json={'full_name':'Casey Reviewer'})
    assert updated.status_code==200 and updated.json()['full_name']=='Casey Reviewer'
    assert client.get('/api/v1/assessments',headers=user_headers).json()['total']==0

def test_assessment_validation_and_real_model_persistence(client,user_headers):
    bad=client.post('/api/v1/assessments/predict',headers=user_headers,json={})
    assert bad.status_code==422
    body={'person_age':35,'person_income':75000,'person_home_ownership':'RENT','person_emp_length':4,
      'loan_intent':'PERSONAL','loan_grade':'B','loan_amnt':12000,'loan_int_rate':10.2,
      'cb_person_default_on_file':'N','cb_person_cred_hist_length':8}
    result=client.post('/api/v1/assessments/predict',headers=user_headers,json=body)
    assert result.status_code==201
    record=result.json()
    assert record['success'] is True and record['assessment_id']==record['id']
    assert record['prediction'] in (0,1) and 0 <= record['default_probability'] <= 1
    assert record['applicant_data']['loan_percent_income']==pytest.approx(12000/75000)
    assert record['model_version'] and record['risk_category'] in ('low','medium','high')
    assert client.get('/api/v1/assessments',headers=user_headers).json()['total']==1
    assert client.get(f"/api/v1/assessments/{record['id']}",headers=user_headers).status_code==200
    assert client.get('/api/v1/dashboard/summary',headers=user_headers).json()['total_assessments']==1
    assert client.get('/api/v1/reports/summary',headers=user_headers).json()['total_assessments']==1
    csv=client.get('/api/v1/reports/export',headers=user_headers)
    assert csv.status_code==200 and str(record['id']) in csv.text
    client.post('/api/v1/auth/register',json={'full_name':'Other Analyst','email':'other@example.com','password':'another-secure-password'})
    other_login=client.post('/api/v1/auth/login',json={'email':'other@example.com','password':'another-secure-password'}).json()
    other_headers={'Authorization':f"Bearer {other_login['access_token']}"}
    assert client.get(f"/api/v1/assessments/{record['id']}",headers=other_headers).status_code==404
    assert client.delete(f"/api/v1/assessments/{record['id']}",headers=other_headers).status_code==404
    assert client.delete(f"/api/v1/assessments/{record['id']}",headers=user_headers).status_code==204

def test_missing_model_returns_service_unavailable(client,user_headers):
    client.app.state.model=None
    body={'person_age':35,'person_income':75000,'person_home_ownership':'RENT','person_emp_length':4,
      'loan_intent':'PERSONAL','loan_grade':'B','loan_amnt':12000,'loan_int_rate':10.2,
      'loan_percent_income':0.16,'cb_person_default_on_file':'N','cb_person_cred_hist_length':8}
    response=client.post('/api/v1/assessments/predict',headers=user_headers,json=body)
    assert response.status_code==503

def test_dashboard_and_csv_export(client,user_headers):
    summary=client.get('/api/v1/dashboard/summary',headers=user_headers)
    assert summary.status_code==200 and summary.json()['total_assessments']==0
    csv=client.get('/api/v1/reports/export',headers=user_headers)
    assert csv.status_code==200 and 'text/csv' in csv.headers['content-type']
