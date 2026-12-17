# Credit model artifact

`credit_risk_pipeline.joblib` is the fitted LightGBM pipeline used by the API. It was trained from the bundled `credit_risk_dataset.csv` with the preprocessing and randomized hyperparameter search represented in `Credit.ipynb` (seed 42, stratified 3-fold CV, F1 search).

To reproduce it from the workspace root, install `backend/requirements.txt` and run `python backend/train_model.py`. The script writes the artifact here and reports cross-validation F1 and holdout ROC-AUC. The API loads this file once at startup and returns HTTP 503 if it is missing or unusable.

The model accepts the 11 raw feature columns documented in `docs/ml-model-documentation.md`. Its probabilities are estimates, are not calibrated lending decisions, and require human review.
