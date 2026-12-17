# CrediScore — AI-Powered Credit Risk Assessment

CrediScore is a human-review support tool for recording credit risk assessments. It does not make lending decisions. The workspace notebook is `Credit.ipynb`; the trained pipeline artifact is not present yet.

## Current setup status

Stage 1 inspected the dataset and notebook and created the project directory skeleton. The dataset has the expected `loan_status` target and 11 applicant features. The notebook's selected model is a tuned LightGBM classifier in a sklearn preprocessing pipeline. Export the real artifact using the notebook cell described in `backend/artifacts/README.md` before enabling predictions.

## Model and limitations

See [model notes](docs/ml-model-documentation.md). Notebook metrics are reported there only as notebook-recorded comparisons, not independently reproduced. Estimated probabilities may be uncalibrated and may reflect historical bias. Provide human review and fairness, privacy, calibration, and legal assessment before operational use; no regulatory compliance is claimed.
