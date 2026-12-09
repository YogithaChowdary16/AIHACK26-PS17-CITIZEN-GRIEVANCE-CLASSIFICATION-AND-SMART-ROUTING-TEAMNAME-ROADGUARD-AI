import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_current_user, require_role
from app.database.session import get_db
from app.models.models import (
    User, Citizen, Officer, Department, Complaint, ComplaintImage,
    ComplaintHistory, DuplicateGroup, RoutingHistory, SLARecord, Feedback, AuditLog
)
from app.schemas.schemas import FeedbackCreate, ReopenRequest
from app.ml.language_detector import detect_language
from app.ml.classifier import classifier_service
from app.ml.urgency import compute_urgency
from app.ml.duplicate_detector import duplicate_detector
from app.services.sla_service import get_sla_hours, build_bilingual_ack

router = APIRouter(prefix="/api/complaints", tags=["Complaints"])

DISTRICT_COORDS = {
    "Vijayawada": (16.5062, 80.6480),
    "Visakhapatnam": (17.6868, 83.2185),
    "Guntur": (16.3067, 80.4365),
    "Tirupati": (13.6288, 79.4192),
    "Hyderabad": (17.3850, 78.4867),
    "Rajahmundry": (17.0005, 81.8040),
    "Kakinada": (16.9891, 82.2475),
    "Nellore": (14.4426, 79.9865),
    "Kurnool": (15.8281, 78.0373),
    "Warangal": (17.9689, 79.5941),
}


@router.post("")
async def submit_complaint(
    title: str = Form(...),
    description: str = Form(...),
    district: str = Form(...),
    area: str = Form(...),
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    image: Optional[UploadFile] = File(None),
    current_user: User = Depends(require_role(["citizen", "admin"])),
    db: Session = Depends(get_db),
):
    citizen = db.query(Citizen).filter(Citizen.user_id == current_user.id).first()

    # 1. Language detection
    lang_res = detect_language(f"{title} {description}")

    # 2. ML Classification
    cls_res = classifier_service.predict(title, description)
    pred_dept = cls_res["department"]
    pred_subcat = cls_res["subcategory"]

    # 3. Duplicate Detection
    recent = db.query(Complaint).order_by(Complaint.created_at.desc()).limit(30).all()
    existing_list = [
        {
            "id": c.id,
            "complaint_code": c.complaint_code,
            "text": f"{c.title} {c.description}",
            "department": c.assigned_department,
            "district": c.district,
            "area": c.area,
            "duplicate_group_id": c.duplicate_group_id,
            "created_at": c.created_at,
        }
        for c in recent
    ]
    dup_res = duplicate_detector.find_duplicate(
        new_text=f"{title} {description}",
        department=pred_dept,
        district=district,
        area=area,
        existing_complaints=existing_list,
    )

    dup_group_id = None
    total_reports = 1
    if dup_res["is_duplicate"] and dup_res["duplicate_group_id"]:
        grp = db.query(DuplicateGroup).filter(DuplicateGroup.id == dup_res["duplicate_group_id"]).first()
        if grp:
            grp.total_reports += 1
            dup_group_id = grp.id
            total_reports = grp.total_reports
    else:
        grp_code = f"GRP-{uuid.uuid4().hex[:8].upper()}"
        grp = DuplicateGroup(
            group_code=grp_code,
            department_name=pred_dept,
            district=district,
            area=area,
            total_reports=1,
        )
        db.add(grp)
        db.flush()
        dup_group_id = grp.id

    # 4. Urgency & Priority Engine
    urg_res = compute_urgency(
        title=title,
        description=description,
        department=pred_dept,
        subcategory=pred_subcat,
        duplicate_count=total_reports,
    )

    # Safety emergencies must never be delayed by low ML confidence
    assigned_dept = pred_dept
    routing_reason = cls_res["explanation"]
    if urg_res["critical_override"] and assigned_dept == "Other":
        assigned_dept = "Police" if "fight" in description.lower() or "fire" in description.lower() else "Electricity"
        routing_reason = f"Safety emergency override routed to {assigned_dept} despite low ML confidence."

    # Assign officer with lowest active workload in department
    dept_obj = db.query(Department).filter(Department.name == assigned_dept).first()
    officer = None
    if dept_obj:
        dept_officers = db.query(Officer).filter(Officer.department_id == dept_obj.id).all()
        if dept_officers:
            officer = min(
                dept_officers,
                key=lambda o: db.query(Complaint).filter(
                    Complaint.assigned_officer_id == o.id,
                    Complaint.status.in_(["Pending", "Processing"]),
                ).count(),
            )

    # Generate unique complaint code
    count = db.query(Complaint).count() + 1
    complaint_code = f"GRV-{count:04d}"

    lat = latitude if latitude is not None else DISTRICT_COORDS.get(district, (16.5062, 80.6480))[0]
    lon = longitude if longitude is not None else DISTRICT_COORDS.get(district, (16.5062, 80.6480))[1]

    acks = build_bilingual_ack(complaint_code, assigned_dept, urg_res["priority"])

    complaint = Complaint(
        complaint_code=complaint_code,
        citizen_id=citizen.id if citizen else None,
        title=title,
        description=description,
        district=district,
        area=area,
        latitude=lat,
        longitude=lon,
        detected_language=lang_res["language"],
        predicted_department=pred_dept,
        predicted_subcategory=pred_subcat,
        confidence=cls_res["confidence"],
        ai_explanation=cls_res["explanation"],
        ai_keywords=", ".join(cls_res["keywords"]),
        assigned_department=assigned_dept,
        assigned_officer_id=officer.id if officer else None,
        urgency_score=urg_res["urgency_score"],
        priority=urg_res["priority"],
        urgency_reason=urg_res["reason"],
        status="Pending",
        duplicate_group_id=dup_group_id,
        is_synthetic=0,
        ack_en=acks["ack_en"],
        ack_te=acks["ack_te"],
    )
    db.add(complaint)
    db.flush()

    # Optional image upload with validation
    if image and image.filename:
        ext = Path(image.filename).suffix.lower()
        if ext not in [".jpg", ".jpeg", ".png", ".webp"]:
            raise HTTPException(status_code=400, detail="Only JPG, PNG, and WEBP images are allowed")
        content = await image.read()
        if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
            raise HTTPException(status_code=400, detail=f"Image exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit")
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        safe_name = f"{complaint_code}_{uuid.uuid4().hex[:8]}{ext}"
        save_path = Path(settings.UPLOAD_DIR) / safe_name
        with open(save_path, "wb") as f:
            f.write(content)
        db.add(ComplaintImage(
            complaint_id=complaint.id,
            file_path=str(save_path),
            original_filename=image.filename,
        ))

    # History, Routing, SLA, Audit
    db.add(ComplaintHistory(
        complaint_id=complaint.id,
        old_status="",
        new_status="Pending",
        remarks="Complaint registered",
        changed_by_user_id=current_user.id,
    ))
    db.add(RoutingHistory(
        complaint_id=complaint.id,
        from_department="Intake",
        to_department=assigned_dept,
        reason=routing_reason,
        routed_by_user_id=current_user.id,
    ))
    sla_hours = get_sla_hours(urg_res["priority"], assigned_dept)
    db.add(SLARecord(
        complaint_id=complaint.id,
        sla_hours=sla_hours,
        due_at=datetime.now(timezone.utc) + timedelta(hours=sla_hours),
        status="On Track",
    ))
    db.add(AuditLog(
        user_id=current_user.id,
        action="COMPLAINT_SUBMITTED",
        target_type="complaint",
        target_id=complaint_code,
    ))
    db.commit()

    return {
        "complaint_code": complaint.complaint_code,
        "detected_language": complaint.detected_language,
        "predicted_department": complaint.predicted_department,
        "predicted_subcategory": complaint.predicted_subcategory,
        "assigned_department": complaint.assigned_department,
        "confidence": complaint.confidence,
        "ai_explanation": complaint.ai_explanation,
        "urgency_score": complaint.urgency_score,
        "priority": complaint.priority,
        "urgency_reason": complaint.urgency_reason,
        "is_duplicate": dup_res["is_duplicate"],
        "duplicate_group_id": dup_group_id,
        "total_reports_in_group": total_reports,
        "ack_en": complaint.ack_en,
        "ack_te": complaint.ack_te,
        "sla_hours": sla_hours,
    }


@router.get("/my")
def my_complaints(current_user: User = Depends(require_role(["citizen", "admin"])), db: Session = Depends(get_db)):
    citizen = db.query(Citizen).filter(Citizen.user_id == current_user.id).first()
    if not citizen:
        return []
    rows = db.query(Complaint).filter(Complaint.citizen_id == citizen.id).order_by(Complaint.created_at.desc()).all()
    return [
        {
            "complaint_code": c.complaint_code,
            "title": c.title,
            "district": c.district,
            "area": c.area,
            "assigned_department": c.assigned_department,
            "priority": c.priority,
            "urgency_score": c.urgency_score,
            "status": c.status,
            "created_at": c.created_at,
        }
        for c in rows
    ]


@router.get("/track/{complaint_code}")
def track_complaint(complaint_code: str, db: Session = Depends(get_db)):
    code = complaint_code.strip().upper()
    c = db.query(Complaint).filter(Complaint.complaint_code == code).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found")
    sla = db.query(SLARecord).filter(SLARecord.complaint_id == c.id).first()
    history = db.query(ComplaintHistory).filter(ComplaintHistory.complaint_id == c.id).order_by(ComplaintHistory.created_at.asc()).all()
    grp = db.query(DuplicateGroup).filter(DuplicateGroup.id == c.duplicate_group_id).first() if c.duplicate_group_id else None
    officer_name = f"{c.assigned_department} Nodal Officer"
    officer_badge = "Assigned"
    if c.assigned_officer_id:
        off = db.query(Officer).filter(Officer.id == c.assigned_officer_id).first()
        if off:
            officer_badge = off.badge_number or "Assigned"
            off_user = db.query(User).filter(User.id == off.user_id).first()
            if off_user:
                officer_name = off_user.full_name
    return {
        "complaint_code": c.complaint_code,
        "title": c.title,
        "district": c.district,
        "area": c.area,
        "detected_language": c.detected_language,
        "assigned_department": c.assigned_department,
        "assigned_officer_name": officer_name,
        "assigned_officer_badge": officer_badge,
        "predicted_subcategory": c.predicted_subcategory,
        "priority": c.priority,
        "urgency_score": c.urgency_score,
        "status": c.status,
        "ack_en": c.ack_en,
        "ack_te": c.ack_te,
        "duplicate_group_code": grp.group_code if grp else None,
        "total_reports": grp.total_reports if grp else 1,
        "sla_status": sla.status if sla else "N/A",
        "sla_due_at": sla.due_at if sla else None,
        "created_at": c.created_at,
        "history": [
            {"old_status": h.old_status, "new_status": h.new_status, "remarks": h.remarks, "created_at": h.created_at}
            for h in history
        ],
    }


@router.post("/{complaint_code}/feedback")
def submit_feedback(
    complaint_code: str,
    payload: FeedbackCreate,
    current_user: User = Depends(require_role(["citizen", "admin"])),
    db: Session = Depends(get_db),
):
    c = db.query(Complaint).filter(Complaint.complaint_code == complaint_code).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found")
    citizen = db.query(Citizen).filter(Citizen.user_id == current_user.id).first()
    fb = Feedback(complaint_id=c.id, citizen_id=citizen.id if citizen else None, rating=payload.rating, comment=payload.comment or "")
    db.add(fb)
    db.commit()
    return {"message": "Feedback recorded", "rating": payload.rating}


@router.post("/{complaint_code}/reopen")
def reopen_complaint(
    complaint_code: str,
    payload: ReopenRequest,
    current_user: User = Depends(require_role(["citizen", "admin"])),
    db: Session = Depends(get_db),
):
    c = db.query(Complaint).filter(Complaint.complaint_code == complaint_code).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found")
    if c.status != "Resolved":
        raise HTTPException(status_code=400, detail="Only Resolved complaints can be reopened")
    c.status = "Reopened"
    db.add(ComplaintHistory(
        complaint_id=c.id,
        old_status="Resolved",
        new_status="Reopened",
        remarks=payload.reason,
        changed_by_user_id=current_user.id,
    ))
    db.commit()
    return {"message": "Complaint reopened", "complaint_code": c.complaint_code, "status": c.status}
