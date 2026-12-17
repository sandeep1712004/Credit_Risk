"""Reproduce the notebook's tuned LightGBM champion pipeline from the bundled dataset."""
from pathlib import Path
import pandas as pd
import joblib
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from lightgbm import LGBMClassifier

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'credit_risk_dataset.csv'
OUTPUT = Path(__file__).resolve().parent / 'artifacts' / 'credit_risk_pipeline.joblib'
NUMERIC = ['person_age','person_income','person_emp_length','loan_amnt','loan_int_rate','loan_percent_income','cb_person_cred_hist_length']
CATEGORICAL = ['person_home_ownership','loan_intent','loan_grade','cb_person_default_on_file']
FEATURES = NUMERIC + CATEGORICAL

def main():
    data = pd.read_csv(DATA).drop_duplicates()
    data['person_emp_length'] = data['person_emp_length'].fillna(data['person_emp_length'].median())
    data['loan_int_rate'] = data['loan_int_rate'].fillna(data['loan_int_rate'].median())
    data = data[(data.person_age <= 100) & (data.person_emp_length <= 60)]
    X, y = data[FEATURES], data['loan_status'].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(X,y,test_size=.2,random_state=42,stratify=y)
    pre = ColumnTransformer([('num',StandardScaler(),NUMERIC),('cat',OneHotEncoder(handle_unknown='ignore'),CATEGORICAL)])
    pipeline = Pipeline([('preprocessor',pre),('classifier',LGBMClassifier(random_state=42,verbose=-1))])
    params = {'classifier__num_leaves':[15,31,63], 'classifier__learning_rate':[.03,.1,.2],
              'classifier__n_estimators':[100,200,300], 'classifier__min_child_samples':[10,20,30]}
    search = RandomizedSearchCV(pipeline,params,n_iter=5,scoring='f1',cv=StratifiedKFold(3,shuffle=True,random_state=42),random_state=42,n_jobs=2,verbose=1)
    search.fit(X_train,y_train)
    model = search.best_estimator_
    model.model_version = 'notebook-lightgbm-randomizedsearch-v1'
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    joblib.dump(model,OUTPUT)
    print(f'Best CV F1: {search.best_score_:.4f}; holdout ROC-AUC: {__import__("sklearn.metrics",fromlist=["roc_auc_score"]).roc_auc_score(y_test,model.predict_proba(X_test)[:,list(model.classes_).index(1)]):.4f}')
    print(f'Saved fitted pipeline to {OUTPUT}')

if __name__ == '__main__': main()
