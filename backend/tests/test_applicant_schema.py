import pytest
from pydantic import ValidationError
from app.schemas import ApplicantInput
from app.ml.features import MODEL_FEATURES
from app.ml.predictor import PredictionError, predict_credit_risk

VALID = {
    'person_age':35,'person_income':75000.0,'person_home_ownership':'RENT','person_emp_length':4.0,
    'loan_intent':'PERSONAL','loan_grade':'B','loan_amnt':12000.0,'loan_int_rate':10.2,
    'cb_person_default_on_file':'N','cb_person_cred_hist_length':8,
}

@pytest.mark.parametrize('field', [field for field in MODEL_FEATURES if field != 'loan_percent_income'])
def test_each_model_field_is_required(field):
    data=VALID.copy(); data.pop(field)
    with pytest.raises(ValidationError): ApplicantInput.model_validate(data)

@pytest.mark.parametrize('field', [field for field in MODEL_FEATURES if field != 'loan_percent_income'])
def test_each_model_field_rejects_null(field):
    data=VALID|{field:None}
    with pytest.raises(ValidationError): ApplicantInput.model_validate(data)

@pytest.mark.parametrize(('field','value'),[
    ('person_age',-1),('person_age',19),('person_age',101),('person_age',35.5),('person_age','35'),
    ('person_income',0),('person_income',-1),('person_income','75000'),('person_income',2_039_785),
    ('person_emp_length',-0.1),('person_emp_length',61),('person_emp_length','four'),
    ('loan_amnt',0),('loan_amnt',-100),('loan_amnt',499),('loan_amnt',35_001),('loan_amnt','12000'),
    ('loan_int_rate',-1),('loan_int_rate',5.41),('loan_int_rate',23.23),('loan_int_rate','10.2'),
    ('cb_person_cred_hist_length',-1),('cb_person_cred_hist_length',1),('cb_person_cred_hist_length',31),
    ('cb_person_cred_hist_length',8.5),('cb_person_cred_hist_length','8'),
    ('loan_percent_income',-0.1),('loan_percent_income',0.84),('loan_percent_income','0.16'),
])
def test_numeric_type_and_training_support_bounds(field,value):
    with pytest.raises(ValidationError): ApplicantInput.model_validate(VALID|{field:value})

@pytest.mark.parametrize(('field','value'),[
    ('person_home_ownership','rent'),('person_home_ownership','LEASE'),
    ('loan_intent','WEDDING'),('loan_intent','personal'),('loan_grade','H'),
    ('cb_person_default_on_file','YES'),('cb_person_default_on_file','y'),
])
def test_categories_match_dataset_casing_and_values(field,value):
    with pytest.raises(ValidationError): ApplicantInput.model_validate(VALID|{field:value})

def test_ratio_is_derived_if_omitted_and_explicit_ratio_is_preserved():
    parsed=ApplicantInput.model_validate(VALID)
    assert parsed.loan_percent_income == pytest.approx(12000/75000)
    explicit=ApplicantInput.model_validate(VALID|{'loan_percent_income':0.16})
    assert explicit.loan_percent_income == 0.16
    with pytest.raises(ValidationError,match='loan_percent_income'):
        ApplicantInput.model_validate(VALID|{'loan_percent_income':0.2})

def test_derived_ratio_cannot_exceed_training_support():
    with pytest.raises(ValidationError,match='loan_percent_income'):
        ApplicantInput.model_validate(VALID|{'person_income':4000.0,'loan_amnt':35000.0})

def test_unexpected_fields_are_rejected():
    with pytest.raises(ValidationError): ApplicantInput.model_validate(VALID|{'loan_term':12})

def test_predictor_uses_exact_feature_order_and_class_one_probability():
    class StubModel:
        classes_=[1,0]
        def predict_proba(self,frame):
            assert tuple(frame.columns)==MODEL_FEATURES
            assert frame.loc[0,'person_age']==35 and frame['person_age'].dtype.kind in 'iu'
            assert frame.loc[0,'person_income']==75000.0 and frame['person_income'].dtype.kind=='f'
            assert frame['person_home_ownership'].dtype==object
            return [[0.73,0.27]]
    result=predict_credit_risk(StubModel(),VALID|{'loan_percent_income':0.16})
    assert result['default_probability']==pytest.approx(0.73)
    assert result['prediction']==1
    assert result['risk_category']=='high'

def test_predictor_rejects_missing_or_unexpected_features():
    class Unused: pass
    with pytest.raises(PredictionError): predict_credit_risk(Unused(),{k:v for k,v in VALID.items() if k!='person_age'})
    with pytest.raises(PredictionError): predict_credit_risk(Unused(),VALID|{'extra':'no'})

def test_model_load_failure_is_logged_and_disables_inference(tmp_path,monkeypatch,caplog):
    import app.ml.model_loader as loader
    artifact=tmp_path/'broken.joblib'; artifact.write_bytes(b'bad artifact')
    def fail_load(_path): raise RuntimeError('broken test artifact')
    monkeypatch.setattr(loader.joblib,'load',fail_load)
    assert loader.load_model(artifact) is None
    assert 'Failed to load or validate model artifact' in caplog.text
