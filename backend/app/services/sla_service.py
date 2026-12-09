"""
SLA Management & Bilingual Acknowledgement Service.
"""
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.models import SLARecord, Complaint


def get_sla_hours(priority: str, department: str = "") -> int:
    if priority == "CRITICAL":
        return 4
    if priority == "HIGH":
        return settings.SLA_HIGH_HOURS
    if priority == "MEDIUM":
        return settings.SLA_MEDIUM_HOURS
    return settings.SLA_LOW_HOURS


def build_bilingual_ack(complaint_code: str, department: str, priority: str) -> dict:
    en = (
        f"Your complaint has been successfully registered. Your complaint ID is {complaint_code}. "
        f"It has been forwarded to the {department} department (Priority: {priority})."
    )
    te = (
        f"మీ ఫిర్యాదు విజయవంతంగా నమోదు చేయబడింది. మీ ఫిర్యాదు ID {complaint_code}. "
        f"సంబంధిత శాఖ ({department}) కు పంపబడింది (ప్రాధాన్యత: {priority})."
    )
    return {"ack_en": en, "ack_te": te}


def update_all_slas(db: Session):
    """Periodic SLA monitor called by APScheduler."""
    now = datetime.now(timezone.utc)
    records = db.query(SLARecord).filter(SLARecord.status.notin_(["Met", "Paused"])).all()
    for sla in records:
        due = sla.due_at
        if due.tzinfo is None:
            due = due.replace(tzinfo=timezone.utc)
        remaining_hours = (due - now).total_seconds() / 3600.0
        if remaining_hours < 0:
            sla.status = "SLA Breached"
            sla.escalation_level = max(1, int(abs(remaining_hours) // 24) + 1)
        elif remaining_hours <= 0.25 * sla.sla_hours:
            sla.status = "Due Soon"
        else:
            sla.status = "On Track"
    db.commit()


def pause_sla(db: Session, complaint_id: int):
    sla = db.query(SLARecord).filter(SLARecord.complaint_id == complaint_id).first()
    if sla and sla.status not in ["Met", "Paused"]:
        sla.status = "Paused"
        sla.paused_at = datetime.now(timezone.utc)
        db.commit()


def resume_sla(db: Session, complaint_id: int):
    sla = db.query(SLARecord).filter(SLARecord.complaint_id == complaint_id).first()
    if sla and sla.status == "Paused" and sla.paused_at:
        now = datetime.now(timezone.utc)
        paused_at = sla.paused_at
        if paused_at.tzinfo is None:
            paused_at = paused_at.replace(tzinfo=timezone.utc)
        paused_secs = int((now - paused_at).total_seconds())
        sla.total_paused_seconds += max(0, paused_secs)
        sla.due_at = sla.due_at + timedelta(seconds=max(0, paused_secs))
        sla.paused_at = None
        sla.status = "On Track"
        db.commit()
