from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.orm import relationship

from app.db.base_class import Base
from app.utils.datetime_utils import utcnow


class EmailVerificationCode(Base):
    __tablename__ = "email_verification_codes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    code_hash = Column(String(128), nullable=False)
    code_salt = Column(String(64), nullable=False)
    purpose = Column(
        String(40),
        nullable=False,
        default="EMAIL_VERIFICATION",
        server_default="EMAIL_VERIFICATION",
    )
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    attempts = Column(Integer, nullable=False, default=0, server_default="0")
    max_attempts = Column(Integer, nullable=False, default=5, server_default="5")
    consumed_at = Column(DateTime(timezone=True), nullable=True)
    invalidated_at = Column(DateTime(timezone=True), nullable=True)
    requested_ip = Column(String(64), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
        index=True,
    )

    user = relationship("User", back_populates="verification_codes")

    __table_args__ = (
        CheckConstraint("attempts >= 0", name="ck_email_codes_attempts_non_negative"),
        CheckConstraint("max_attempts > 0", name="ck_email_codes_max_attempts_positive"),
        Index("ix_email_codes_user_purpose_created", "user_id", "purpose", "created_at"),
        Index(
            "uq_active_email_code_per_user_purpose",
            "user_id",
            "purpose",
            unique=True,
            postgresql_where=text("consumed_at IS NULL AND invalidated_at IS NULL"),
            sqlite_where=text("consumed_at IS NULL AND invalidated_at IS NULL"),
        ),
    )
