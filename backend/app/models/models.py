from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey, Index
)
from sqlalchemy.orm import relationship
from app.database.session import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(32), nullable=False, index=True)  # citizen, officer, admin
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class Department(Base):
    __tablename__ = "departments"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text, default="")
    default_sla_hours = Column(Integer, default=72)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class Citizen(Base):
    __tablename__ = "citizens"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    phone = Column(String(32), default="")
    district = Column(String(100), default="")
    area = Column(String(100), default="")
    user = relationship("User")


class Officer(Base):
    __tablename__ = "officers"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False)
    district = Column(String(100), default="All")
    badge_number = Column(String(50), default="")
    user = relationship("User")
    department = relationship("Department")


class DuplicateGroup(Base):
    __tablename__ = "duplicate_groups"
    id = Column(Integer, primary_key=True, index=True)
    group_code = Column(String(64), unique=True, nullable=False, index=True)
    department_name = Column(String(100), nullable=False)
    district = Column(String(100), nullable=False)
    area = Column(String(100), nullable=False)
    total_reports = Column(Integer, default=1)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class Complaint(Base):
    __tablename__ = "complaints"
    id = Column(Integer, primary_key=True, index=True)
    complaint_code = Column(String(32), unique=True, nullable=False, index=True)
    citizen_id = Column(Integer, ForeignKey("citizens.id"), nullable=True)
    title = Column(String(300), nullable=False)
    description = Column(Text, nullable=False)
    district = Column(String(100), nullable=False, index=True)
    area = Column(String(100), nullable=False, index=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    detected_language = Column(String(32), default="en")
    predicted_department = Column(String(100), nullable=False, index=True)
    predicted_subcategory = Column(String(120), default="Manual triage")
    confidence = Column(Float, default=0.0)
    ai_explanation = Column(Text, default="")
    ai_keywords = Column(Text, default="")

    assigned_department = Column(String(100), nullable=False, index=True)
    assigned_officer_id = Column(Integer, ForeignKey("officers.id"), nullable=True)

    urgency_score = Column(Integer, default=20)
    priority = Column(String(16), default="LOW", index=True)  # HIGH, MEDIUM, LOW
    urgency_reason = Column(Text, default="")

    status = Column(String(32), default="Pending", index=True)  # Pending, Processing, Awaiting Information, Resolved, Reopened
    duplicate_group_id = Column(Integer, ForeignKey("duplicate_groups.id"), nullable=True)
    is_synthetic = Column(Integer, default=0, index=True)

    ack_en = Column(Text, default="")
    ack_te = Column(Text, default="")

    created_at = Column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    resolved_at = Column(DateTime(timezone=True), nullable=True)

    duplicate_group = relationship("DuplicateGroup")


class ComplaintImage(Base):
    __tablename__ = "complaint_images"
    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id"), nullable=False)
    file_path = Column(String(500), nullable=False)
    original_filename = Column(String(255), nullable=False)
    uploaded_at = Column(DateTime(timezone=True), default=utcnow)


class ComplaintHistory(Base):
    __tablename__ = "complaint_history"
    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id"), nullable=False, index=True)
    old_status = Column(String(32), default="")
    new_status = Column(String(32), nullable=False)
    remarks = Column(Text, default="")
    changed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class RoutingHistory(Base):
    __tablename__ = "routing_history"
    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id"), nullable=False, index=True)
    from_department = Column(String(100), default="")
    to_department = Column(String(100), nullable=False)
    reason = Column(Text, default="")
    routed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class SLARecord(Base):
    __tablename__ = "sla_records"
    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id"), unique=True, nullable=False)
    sla_hours = Column(Integer, nullable=False)
    due_at = Column(DateTime(timezone=True), nullable=False, index=True)
    status = Column(String(32), default="On Track", index=True)  # On Track, At Risk, Overdue, Paused, Met
    escalation_level = Column(Integer, default=0)
    paused_at = Column(DateTime(timezone=True), nullable=True)
    total_paused_seconds = Column(Integer, default=0)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Feedback(Base):
    __tablename__ = "feedback"
    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id"), nullable=False)
    citizen_id = Column(Integer, ForeignKey("citizens.id"), nullable=True)
    rating = Column(Integer, nullable=False)
    comment = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)


class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(String(100), nullable=False)
    target_type = Column(String(64), default="")
    target_id = Column(String(64), default="")
    details = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)


class AICorrection(Base):
    __tablename__ = "ai_corrections"
    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id"), nullable=False, index=True)
    original_department = Column(String(100), nullable=False)
    original_urgency = Column(String(16), nullable=False)
    original_subcategory = Column(String(120), default="")
    corrected_department = Column(String(100), nullable=False)
    corrected_urgency = Column(String(16), nullable=False)
    corrected_subcategory = Column(String(120), default="")
    correction_reason = Column(Text, default="")
    corrected_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    is_verified_for_training = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
