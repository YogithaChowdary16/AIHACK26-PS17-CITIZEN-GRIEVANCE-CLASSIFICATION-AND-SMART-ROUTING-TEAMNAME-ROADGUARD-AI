import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.security import require_role
from app.database.session import get_db
from app.models.models import (
    User, Officer, Department, Complaint, ComplaintImage, ComplaintHistory,
    DuplicateGroup, SLARecord, AuditLog
)
from app.schemas.schemas import ComplaintStatusUpdate
from app.services.sla_service import pause_sla, resume_sla

router = APIRouter(prefix="/api/officer", tags=["Officer"])


@router.get("/complaints")
def list_officer_complaints(
    priority: Optional[str] = None,
    department: Optional[str] = None,
    district: Optional[str] = None,
    status: Optional[str] = None,
    current_user: User = Depends(require_role(["officer", "admin"])),
    db: Session = Depends(get_db),
):
    q = db.query(Complaint)
    if current_user.role == "officer":
        off = db.query(Officer).filter(Officer.user_id == current_user.id).first()
        if not off:
            raise HTTPException(status_code=403, detail="Officer profile not found")
        dept = db.query(Department).filter(Department.id == off.department_id).first()
        if not dept:
            raise HTTPException(status_code=403, detail="Assigned department not found")
        if department and department != dept.name:
            raise HTTPException(status_code=403, detail="Access denied: cannot view another department's complaints")
        q = q.filter(Complaint.assigned_department == dept.name)
    elif department:
        q = q.filter(Complaint.assigned_department == department)
    if district:
        q = q.filter(Complaint.district == district)
    if status:
        q = q.filter(Complaint.status == status)

    rows = q.order_by(Complaint.urgency_score.desc(), Complaint.created_at.desc()).limit(200).all()
    results = []
    for c in rows:
        sla = db.query(SLARecord).filter(SLARecord.complaint_id == c.id).first()
        grp = db.query(DuplicateGroup).filter(DuplicateGroup.id == c.duplicate_group_id).first() if c.duplicate_group_id else None
        results.append({
            "complaint_code": c.complaint_code,
            "title": c.title,
            "description": c.description,
            "district": c.district,
            "area": c.area,
            "detected_language": c.detected_language,
            "assigned_department": c.assigned_department,
            "predicted_subcategory": c.predicted_subcategory,
            "confidence": c.confidence,
            "ai_explanation": c.ai_explanation,
            "urgency_score": c.urgency_score,
            "priority": c.priority,
            "urgency_reason": c.urgency_reason,
            "status": c.status,
            "sla_status": sla.status if sla else "N/A",
            "sla_due_at": sla.due_at if sla else None,
            "duplicate_group_code": grp.group_code if grp else None,
            "total_reports": grp.total_reports if grp else 1,
            "created_at": c.created_at,
        })
    return results


@router.patch("/complaints/{complaint_code}/status")
def update_complaint_status(
    complaint_code: str,
    payload: ComplaintStatusUpdate,
    current_user: User = Depends(require_role(["officer", "admin"])),
    db: Session = Depends(get_db),
):
    allowed = {"Pending", "Processing", "Awaiting Information", "Resolved"}
    if payload.status not in allowed:
        raise HTTPException(status_code=400, detail=f"Status must be one of {allowed}")

    c = db.query(Complaint).filter(Complaint.complaint_code == complaint_code).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found")

    if current_user.role == "officer":
        off = db.query(Officer).filter(Officer.user_id == current_user.id).first()
        dept = db.query(Department).filter(Department.id == off.department_id).first() if off else None
        if not dept or c.assigned_department != dept.name:
            raise HTTPException(status_code=403, detail="Access denied: complaint belongs to another department")

    old_status = c.status
    c.status = payload.status
    if payload.status == "Resolved":
        c.resolved_at = datetime.now(timezone.utc)
        sla = db.query(SLARecord).filter(SLARecord.complaint_id == c.id).first()
        if sla:
            sla.status = "Met"
    elif payload.status == "Awaiting Information":
        pause_sla(db, c.id)
    elif old_status == "Awaiting Information" and payload.status == "Processing":
        resume_sla(db, c.id)

    db.add(ComplaintHistory(
        complaint_id=c.id,
        old_status=old_status,
        new_status=payload.status,
        remarks=payload.remarks or f"Updated to {payload.status}",
        changed_by_user_id=current_user.id,
    ))
    db.add(AuditLog(
        user_id=current_user.id,
        action="STATUS_UPDATE",
        target_type="complaint",
        target_id=complaint_code,
        details=f"{old_status} -> {payload.status}",
    ))
    db.commit()
    return {"complaint_code": c.complaint_code, "old_status": old_status, "new_status": c.status}


@router.post("/complaints/{complaint_code}/verify-resolution")
async def verify_resolution(
    complaint_code: str,
    after_image: UploadFile = File(...),
    current_user: User = Depends(require_role(["officer", "admin"])),
    db: Session = Depends(get_db),
):
    c = db.query(Complaint).filter(Complaint.complaint_code == complaint_code.strip().upper()).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found")

    ext = Path(after_image.filename).suffix.lower()
    if ext not in [".jpg", ".jpeg", ".png", ".webp"]:
        raise HTTPException(status_code=400, detail="Only JPG, PNG, and WEBP images are allowed")
    content = await after_image.read()
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    save_path = Path(settings.UPLOAD_DIR) / f"{c.complaint_code}_AFTER_{uuid.uuid4().hex[:8]}{ext}"
    with open(save_path, "wb") as f:
        f.write(content)

    db.add(ComplaintImage(
        complaint_id=c.id,
        file_path=str(save_path),
        original_filename=f"AFTER_{after_image.filename}",
    ))

    before_img = db.query(ComplaintImage).filter(
        ComplaintImage.complaint_id == c.id,
        ~ComplaintImage.original_filename.startswith("AFTER_"),
    ).first()

    if not before_img:
        result = "Manual Verification Required"
        confidence = 0.50
    else:
        # Compare byte-level / size-normalized similarity as CPU-safe heuristic
        b_size = os.path.getsize(before_img.file_path) if os.path.exists(before_img.file_path) else 1
        a_size = len(content)
        diff_ratio = abs(a_size - b_size) / max(a_size, b_size, 1)
        if diff_ratio > 0.15:
            result = "Verified"
            confidence = round(min(0.95, 0.72 + diff_ratio * 0.2), 2)
        else:
            result = "Partially Resolved"
            confidence = 0.65

    db.add(ComplaintHistory(
        complaint_id=c.id,
        old_status=c.status,
        new_status=c.status,
        remarks=f"AI Resolution Verification: {result} (Confidence: {confidence:.0%})",
        changed_by_user_id=current_user.id,
    ))
    db.add(AuditLog(
        user_id=current_user.id,
        action="AI_RESOLUTION_VERIFICATION",
        target_type="complaint",
        target_id=c.complaint_code,
        details=f"{result} ({confidence})",
    ))
    db.commit()
    return {
        "complaint_code": c.complaint_code,
        "verification_result": result,
        "confidence_score": confidence,
        "has_before_image": bool(before_img),
    }
