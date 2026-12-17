import logging
from dataclasses import dataclass
import pandas as pd
from app.core.config import settings
from app.ml.features import MODEL_FEATURES

logger = logging.getLogger(__name__)

@dataclass
class PredictionError(Exception):
    message: str

    def __str__(self):
        return self.message

def predict_credit_risk(model, applicant_data: dict) -> dict:
    """Run the loaded raw-feature pipeline once; never preprocess/retrain here."""
    incoming = tuple(applicant_data.keys())
    missing = sorted(set(MODEL_FEATURES) - set(incoming))
    unexpected = sorted(set(incoming) - set(MODEL_FEATURES))
    if missing or unexpected:
        logger.error('Model input contract mismatch; missing=%s unexpected=%s', missing, unexpected)
        raise PredictionError('Applicant fields do not match the model feature schema.')
    frame = pd.DataFrame([{feature: applicant_data[feature] for feature in MODEL_FEATURES}], columns=MODEL_FEATURES)
    logger.info('Preparing prediction: features=%s dtypes=%s', list(frame.columns), frame.dtypes.astype(str).to_dict())
    try:
        if not callable(getattr(model, 'predict_proba', None)):
            raise PredictionError('The loaded pipeline does not support probability estimates.')
        classes = list(model.classes_) if hasattr(model, 'classes_') else list(model.named_steps['classifier'].classes_)
        if 1 not in classes:
            raise PredictionError('The loaded pipeline does not expose the dataset default class (1).')
        probabilities = model.predict_proba(frame)[0]
        default_probability = float(probabilities[classes.index(1)])
        prediction = int(default_probability >= settings.model_threshold)
    except PredictionError:
        raise
    except Exception as exc:
        logger.exception('Model inference failed; incoming_features=%s dtypes=%s', list(frame.columns), frame.dtypes.astype(str).to_dict())
        raise PredictionError('The trained pipeline rejected the applicant feature values. Check the API log for the inference error.') from exc
    risk = 'low' if default_probability < settings.risk_low_max else 'medium' if default_probability < settings.risk_medium_max else 'high'
    return {'prediction': prediction, 'default_probability': default_probability, 'risk_category': risk}
