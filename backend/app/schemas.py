from datetime import datetime
import math
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

class RegisterInput(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator('full_name')
    @classmethod
    def name_not_blank(cls, value):
        value = value.strip()
        if len(value) < 2:
            raise ValueError('Full name must contain at least 2 characters')
        return value

class LoginInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=160)

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime

class ApplicantInput(BaseModel):
    model_config = ConfigDict(strict=True, extra='forbid', str_strip_whitespace=True)

    # The notebook explicitly filters ages above 100 and employment above 60.
    # Other numeric limits use extrema observed in the cleaned bundled CSV.
    person_age: int = Field(ge=20, le=100)
    person_income: float = Field(ge=4_000, le=2_039_784)
    person_home_ownership: str = Field(pattern='^(RENT|OWN|MORTGAGE|OTHER)$')
    person_emp_length: float = Field(ge=0, le=60)
    loan_intent: str = Field(pattern='^(PERSONAL|EDUCATION|MEDICAL|VENTURE|HOMEIMPROVEMENT|DEBTCONSOLIDATION)$')
    loan_grade: str = Field(pattern='^[A-G]$')
    loan_amnt: float = Field(ge=500, le=35_000)
    loan_int_rate: float = Field(ge=5.42, le=23.22)
    loan_percent_income: float | None = Field(default=None, ge=0, le=0.83)
    cb_person_default_on_file: str = Field(pattern='^(Y|N)$')
    cb_person_cred_hist_length: int = Field(ge=2, le=30)
    applicant_reference: str = Field(default='Applicant', min_length=1, max_length=100)

    @model_validator(mode='before')
    @classmethod
    def derive_ratio_when_omitted(cls, value):
        if not isinstance(value, dict):
            return value
        income, amount = value.get('person_income'), value.get('loan_amnt')
        if (isinstance(income, (int, float)) and not isinstance(income, bool) and math.isfinite(income) and income > 0
                and isinstance(amount, (int, float)) and not isinstance(amount, bool) and math.isfinite(amount) and amount > 0):
            calculated = amount / income
            supplied = value.get('loan_percent_income')
            if supplied is None:
                value = value.copy()
                value['loan_percent_income'] = calculated
            elif (isinstance(supplied, (int, float)) and not isinstance(supplied, bool) and math.isfinite(supplied)
                    and not math.isclose(supplied, calculated, abs_tol=0.0051)):
                raise ValueError('loan_percent_income must match loan_amnt / person_income (within dataset rounding)')
        return value

class AssessmentOut(BaseModel):
    id: int
    applicant_reference: str
    applicant_data: dict
    prediction: int
    prediction_label: str
    risk_category: str
    default_probability: float
    model_version: str | None
    created_at: datetime

