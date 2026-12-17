from datetime import datetime
from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, JSON, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship, synonym
from app.models.base import Base

class CreditAssessment(Base):
    __tablename__ = "credit_assessments"
    __table_args__ = (Index("ix_assessment_user_created", "user_id", "created_at"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    applicant_reference: Mapped[str] = mapped_column(String(100), nullable=False)
    applicant_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    prediction: Mapped[int] = mapped_column(Integer, nullable=False)
    risk_category: Mapped[str] = mapped_column(String(24), nullable=False)
    default_probability: Mapped[float | None] = mapped_column(Float)
    non_default_probability: Mapped[float | None] = mapped_column(Float)
    threshold_used: Mapped[float] = mapped_column(Float, nullable=False)
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    model_version: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    user = relationship("User", back_populates="assessments")
    applicant_features = synonym('applicant_data')
    predicted_class = synonym('prediction')
    risk_label = synonym('risk_category')
