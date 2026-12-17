import csv
import io
from datetime import date, datetime, time, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.config import settings
from app.database.connection import get_db
from app.dependencies import current_user
from app.models import AuditLog, CreditAssessment, User
from app.schemas import ApplicantInput, LoginInput, RegisterInput, UserOut, UserUpdate
from app.security import create_access_token, hash_password, verify_password
from app.ml.features import MODEL_FEATURES
from app.ml.predictor import PredictionError, predict_credit_risk

router = APIRouter(prefix='/api/v1')

def audit(db: Session, user_id: int | None, action: str, description: str, resource_id: str | None = None):
    db.add(AuditLog(user_id=user_id, action=action, description=description, resource_type='application', resource_id=resource_id))

def user_payload(user: User):
    return UserOut.model_validate(user).model_dump(mode='json')

def assessment_payload(row: CreditAssessment):
    return {'success': True, 'id': row.id, 'assessment_id': row.id, 'applicant_reference': row.applicant_reference, 'applicant_data': row.applicant_data,
            'prediction': row.predicted_class, 'prediction_label': 'Default' if row.predicted_class == 1 else 'Non-default',
            'risk_category': row.risk_label, 'default_probability': row.default_probability,
            'model_version': row.model_version or row.model_name, 'model_available': True, 'created_at': row.created_at}

@router.post('/auth/register', status_code=201)
def register(data: RegisterInput, db: Session = Depends(get_db)):
    email = str(data.email).lower()
    if db.scalar(select(User.id).where(func.lower(User.email) == email)):
        raise HTTPException(409, 'An account with this email already exists')
    user = User(full_name=data.full_name, email=email, hashed_password=hash_password(data.password))
    db.add(user)
    try:
        db.flush(); audit(db, user.id, 'user.register', 'User registered'); db.commit(); db.refresh(user)
    except IntegrityError:
        db.rollback(); raise HTTPException(409, 'An account with this email already exists')
    except Exception:
        db.rollback(); raise
    return {'message': 'Registration successful', 'user': user_payload(user)}

@router.post('/auth/login')
def login(data: LoginInput, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(func.lower(User.email) == str(data.email).lower()))
    if user is None or not verify_password(data.password, user.hashed_password) or not user.is_active:
        raise HTTPException(401, 'Email or password is incorrect')
    audit(db, user.id, 'user.login', 'User signed in'); db.commit()
    return {'access_token': create_access_token(user.id), 'token_type': 'bearer', 'user': user_payload(user)}

@router.get('/auth/me')
@router.get('/users/me')
def me(user: User = Depends(current_user)):
    return user_payload(user)

@router.post('/auth/logout')
def logout(user: User = Depends(current_user), db: Session = Depends(get_db)):
    # Access tokens are stateless; client removes its token. Short expiration bounds token lifetime.
    audit(db, user.id, 'user.logout', 'User signed out'); db.commit()
    return {'message': 'Signed out. Remove the access token from the client.'}

@router.put('/users/me')
def update_me(data: UserUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if data.full_name is not None:
        name = data.full_name.strip()
        if len(name) < 2: raise HTTPException(422, 'Full name must contain at least 2 characters')
        user.full_name = name
    audit(db, user.id, 'user.update', 'Profile updated'); db.commit(); db.refresh(user)
    return user_payload(user)

def owned_assessment(db: Session, user_id: int, assessment_id: int):
    row = db.scalar(select(CreditAssessment).where(CreditAssessment.id == assessment_id, CreditAssessment.user_id == user_id))
    if row is None: raise HTTPException(404, 'Assessment not found')
    return row

@router.post('/assessments/predict', status_code=201)
def predict(data: ApplicantInput, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    model = getattr(request.app.state, 'model', None)
    if model is None: raise HTTPException(503, 'Credit model is unavailable. Install the trained model artifact and restart the API.')
    values = data.model_dump(include=set(MODEL_FEATURES))
    try:
        result = predict_credit_risk(model, values)
    except PredictionError as exc:
        raise HTTPException(503, str(exc))
    prediction = result['prediction']
    default_probability = result['default_probability']
    risk = result['risk_category']
    model_version = getattr(model, 'model_version', None) or model.__class__.__name__
    row = CreditAssessment(user_id=user.id, applicant_reference=data.applicant_reference, applicant_features=values,
        predicted_class=prediction, risk_label=risk, default_probability=default_probability,
        non_default_probability=1-default_probability, threshold_used=settings.model_threshold,
        model_name=model.__class__.__name__, model_version=model_version)
    db.add(row)
    try:
        db.flush(); audit(db, user.id, 'assessment.predict', 'Assessment predicted and saved', str(row.id)); db.commit(); db.refresh(row)
    except Exception:
        db.rollback(); raise
    return assessment_payload(row)

@router.get('/assessments')
@router.get('/history')
def list_assessments(user: User = Depends(current_user), db: Session = Depends(get_db),
    page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=100),
    search: str | None = None, risk_category: str | None = None, date_from: date | None = None, date_to: date | None = None):
    stmt = select(CreditAssessment).where(CreditAssessment.user_id == user.id)
    if search: stmt = stmt.where(CreditAssessment.applicant_reference.ilike(f'%{search}%'))
    if risk_category: stmt = stmt.where(CreditAssessment.risk_label == risk_category.lower())
    if date_from: stmt = stmt.where(CreditAssessment.created_at >= datetime.combine(date_from, time.min, timezone.utc))
    if date_to: stmt = stmt.where(CreditAssessment.created_at < datetime.combine(date_to + timedelta(days=1), time.min, timezone.utc))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(CreditAssessment.created_at.desc()).offset((page-1)*page_size).limit(page_size)).all()
    return {'items': [assessment_payload(r) for r in rows], 'page': page, 'page_size': page_size, 'total': total, 'pages': (total+page_size-1)//page_size}

@router.get('/assessments/{assessment_id}')
def get_assessment(assessment_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return assessment_payload(owned_assessment(db, user.id, assessment_id))

@router.delete('/assessments/{assessment_id}', status_code=204)
def delete_assessment(assessment_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = owned_assessment(db, user.id, assessment_id)
    audit(db, user.id, 'assessment.delete', 'Assessment deleted', str(row.id)); db.delete(row); db.commit()
    return Response(status_code=204)

def stats(db: Session, user_id: int):
    rows = db.scalars(select(CreditAssessment).where(CreditAssessment.user_id == user_id)).all()
    groups = {name: sum(1 for r in rows if r.risk_label == name) for name in ('low','medium','high')}
    return {'total_assessments': len(rows), 'low_risk_assessments': groups['low'], 'medium_risk_assessments': groups['medium'],
        'high_risk_assessments': groups['high'], 'average_default_probability': sum(r.default_probability or 0 for r in rows)/len(rows) if rows else None,
        'risk_distribution': groups}

@router.get('/dashboard/summary')
def dashboard_summary(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(CreditAssessment).where(CreditAssessment.user_id == user.id).order_by(CreditAssessment.created_at.desc()).limit(5)).all()
    return {**stats(db, user.id), 'recent_assessments': [assessment_payload(r) for r in rows]}

@router.get('/dashboard/analytics')
@router.get('/reports/summary')
def analytics(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(CreditAssessment).where(CreditAssessment.user_id == user.id).order_by(CreditAssessment.created_at)).all()
    trends: dict[str, int] = {}
    for row in rows:
        key = row.created_at.date().isoformat(); trends[key] = trends.get(key, 0)+1
    return {**stats(db, user.id), 'assessment_trend': [{'date': k, 'count': v} for k,v in trends.items()]}

@router.get('/reports/export')
def export_report(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(CreditAssessment).where(CreditAssessment.user_id == user.id).order_by(CreditAssessment.created_at.desc())).all()
    stream = io.StringIO(); writer = csv.writer(stream)
    writer.writerow(['id','applicant_reference','created_at','prediction','risk_category','default_probability','model_version'])
    for r in rows: writer.writerow([r.id,r.applicant_reference,r.created_at.isoformat(),r.predicted_class,r.risk_label,r.default_probability,r.model_version or r.model_name])
    return StreamingResponse(iter([stream.getvalue()]), media_type='text/csv', headers={'Content-Disposition':'attachment; filename="crediscore-report.csv"'})
