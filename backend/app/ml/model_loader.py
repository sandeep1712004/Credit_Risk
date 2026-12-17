import logging
from pathlib import Path
import joblib
from app.ml.features import MODEL_FEATURES

logger = logging.getLogger(__name__)

def load_model(path: Path):
    path = path.resolve()
    if not path.is_file():
        logger.warning("Model artifact missing at %s; inference disabled", path)
        return None
    try:
        model = joblib.load(path)
        actual = tuple(getattr(model, 'feature_names_in_', ()))
        if actual != MODEL_FEATURES:
            raise ValueError(f'Model feature contract mismatch: expected={MODEL_FEATURES}, actual={actual}')
        if not callable(getattr(model, 'predict_proba', None)):
            raise ValueError('Loaded model is missing predict_proba()')
        classes = list(model.classes_) if hasattr(model, 'classes_') else list(model.named_steps['classifier'].classes_)
        if 0 not in classes or 1 not in classes:
            raise ValueError(f'Model classes must include 0 and 1; got {classes}')
    except Exception:
        logger.exception('Failed to load or validate model artifact at %s', path)
        return None
    logger.info('Loaded validated model artifact at %s; features=%s classes=%s', path, actual, classes)
    return model
