"""Raw model feature contract, in the order used to train the fitted pipeline."""
MODEL_FEATURES = (
    # ColumnTransformer records numeric columns first, then categorical columns.
    'person_age', 'person_income', 'person_emp_length', 'loan_amnt', 'loan_int_rate',
    'loan_percent_income', 'cb_person_cred_hist_length', 'person_home_ownership',
    'loan_intent', 'loan_grade', 'cb_person_default_on_file',
)
