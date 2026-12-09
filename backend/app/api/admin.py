import csv
import io
import json
import uuid
from pathlib import Path
from typing import Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import require_role
from app.database.session import get_db
from app.models.models import (
    User, Officer, Complaint, Department, DuplicateGroup, RoutingHistory, SLARecord, AuditLog, AICorrection, Feedback
)
from app.schemas.schemas import ComplaintReassign, PriorityOverride

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.get("/stats")
def get_admin_stats(
    current_user: User = Depends(require_role(["admin", "officer"])),
    db: Session = Depends(get_db),
):
    total = db.query(Complaint).count()
    high = db.query(Complaint).filter(Complaint.priority == "HIGH").count()
    medium = db.query(Complaint).filter(Complaint.priority == "MEDIUM").count()
    low = db.query(Complaint).filter(Complaint.priority == "LOW").count()

    pending = db.query(Complaint).filter(Complaint.status == "Pending").count()
    processing = db.query(Complaint).filter(Complaint.status == "Processing").count()
    resolved = db.query(Complaint).filter(Complaint.status == "Resolved").count()
    manual_triage = db.query(Complaint).filter(Complaint.assigned_department == "Other").count()
    overdue = db.query(SLARecord).filter(SLARecord.status == "Overdue").count()

    sla_total = db.query(SLARecord).count()
    sla_compliant = db.query(SLARecord).filter(SLARecord.status != "Overdue").count()
    sla_compliance_pct = round((sla_compliant / sla_total * 100.0), 2) if sla_total > 0 else 100.0

    # Average resolution time (hours)
    resolved_rows = db.query(Complaint).filter(Complaint.resolved_at.isnot(None)).all()
    if resolved_rows:
        hrs = [(c.resolved_at - c.created_at).total_seconds() / 3600.0 for c in resolved_rows if c.resolved_at and c.created_at]
        avg_res_hours = round(sum(hrs) / len(hrs), 2) if hrs else 0.0
    else:
        avg_res_hours = 0.0

    dept_stats = [
        {"department": d, "count": cnt}
        for d, cnt in db.query(Complaint.assigned_department, func.count(Complaint.id)).group_by(Complaint.assigned_department).all()
    ]
    district_stats = [
        {"district": dist, "count": cnt}
        for dist, cnt in db.query(Complaint.district, func.count(Complaint.id)).group_by(Complaint.district).all()
    ]
    dup_groups = db.query(DuplicateGroup).filter(DuplicateGroup.total_reports > 1).count()

    return {
        "total_complaints": total,
        "priority_counts": {"HIGH": high, "MEDIUM": medium, "LOW": low},
        "status_counts": {"Pending": pending, "Processing": processing, "Resolved": resolved},
        "overdue_complaints": overdue,
        "manual_triage_complaints": manual_triage,
        "sla_compliance_pct": sla_compliance_pct,
        "avg_resolution_hours": avg_res_hours,
        "duplicate_clusters_count": dup_groups,
        "department_stats": dept_stats,
        "district_stats": district_stats,
    }


@router.get("/complaints")
def list_all_admin_complaints(
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db),
):
    rows = db.query(Complaint).order_by(Complaint.created_at.desc()).limit(500).all()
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
            "detected_language": c.detected_language,
            "created_at": c.created_at,
        }
        for c in rows
    ]


@router.get("/complaints/{complaint_code}")
def get_admin_complaint_detail(
    complaint_code: str,
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db),
):
    c = db.query(Complaint).filter(Complaint.complaint_code == complaint_code.strip().upper()).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found")
    return {
        "complaint_code": c.complaint_code,
        "title": c.title,
        "description": c.description,
        "predicted_department": c.predicted_department,
        "predicted_subcategory": c.predicted_subcategory,
        "assigned_department": c.assigned_department,
        "priority": c.priority,
        "status": c.status,
        "confidence": c.confidence,
        "ai_explanation": c.ai_explanation,
    }


@router.post("/complaints/{complaint_code}/reassign")
def reassign_complaint(
    complaint_code: str,
    payload: ComplaintReassign,
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db),
):
    c = db.query(Complaint).filter(Complaint.complaint_code == complaint_code).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found")
    old_dept = c.assigned_department
    c.assigned_department = payload.department
    db.add(RoutingHistory(
        complaint_id=c.id,
        from_department=old_dept,
        to_department=payload.department,
        reason=payload.reason,
        routed_by_user_id=current_user.id,
    ))
    db.add(AuditLog(
        user_id=current_user.id,
        action="ADMIN_REASSIGN",
        target_type="complaint",
        target_id=complaint_code,
        details=f"{old_dept} -> {payload.department}: {payload.reason}",
    ))
    db.commit()
    return {"complaint_code": complaint_code, "from_department": old_dept, "to_department": payload.department}


@router.post("/complaints/{complaint_code}/priority")
def override_priority(
    complaint_code: str,
    payload: PriorityOverride,
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db),
):
    if payload.priority not in {"HIGH", "MEDIUM", "LOW"}:
        raise HTTPException(status_code=400, detail="Priority must be HIGH, MEDIUM, or LOW")
    c = db.query(Complaint).filter(Complaint.complaint_code == complaint_code).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found")
    old_p = c.priority
    c.priority = payload.priority
    c.urgency_reason = f"Admin override ({old_p} -> {payload.priority}): {payload.reason}"
    db.add(AuditLog(
        user_id=current_user.id,
        action="PRIORITY_OVERRIDE",
        target_type="complaint",
        target_id=complaint_code,
        details=f"{old_p} -> {payload.priority}: {payload.reason}",
    ))
    db.commit()
    return {"complaint_code": complaint_code, "priority": c.priority}


@router.get("/export/csv")
def export_csv(
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db),
):
    rows = db.query(Complaint).order_by(Complaint.created_at.desc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["complaint_code", "title", "district", "area", "department", "priority", "urgency_score", "status", "language", "created_at"])
    for c in rows:
        writer.writerow([c.complaint_code, c.title, c.district, c.area, c.assigned_department, c.priority, c.urgency_score, c.status, c.detected_language, c.created_at])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=smartgrievance_report.csv"},
    )


@router.get("/hotspots")
def get_hotspots(
    department: Optional[str] = None,
    priority: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Public aggregated hotspot coordinates (no PII)."""
    q = db.query(Complaint).filter(Complaint.latitude.isnot(None), Complaint.longitude.isnot(None))
    if department:
        q = q.filter(Complaint.assigned_department == department)
    if priority:
        q = q.filter(Complaint.priority == priority)
    rows = q.limit(500).all()
    return [
        {
            "complaint_code": c.complaint_code,
            "district": c.district,
            "area": c.area,
            "department": c.assigned_department,
            "priority": c.priority,
            "urgency_score": c.urgency_score,
            "latitude": c.latitude,
            "longitude": c.longitude,
            "is_synthetic": c.is_synthetic,
        }
        for c in rows
    ]


@router.get("/monthly-analytics")
def get_monthly_analytics(
    year: Optional[int] = None,
    priority: Optional[str] = None,
    db: Session = Depends(get_db),
):
    target_year = year or datetime.now(timezone.utc).year
    months = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"
    ]
    monthly = [
        {"month": m, "short": m[:3], "total": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
        for m in months
    ]

    q = db.query(Complaint)
    if priority and priority in {"HIGH", "MEDIUM", "LOW"}:
        q = q.filter(Complaint.priority == priority)

    rows = q.all()
    for c in rows:
        if not c.created_at:
            continue
        if c.created_at.year != target_year:
            continue
        m_idx = c.created_at.month - 1
        if 0 <= m_idx < 12:
            monthly[m_idx]["total"] += 1
            if c.priority in ("HIGH", "MEDIUM", "LOW"):
                monthly[m_idx][c.priority] += 1

    totals = {
        "total": sum(x["total"] for x in monthly),
        "HIGH": sum(x["HIGH"] for x in monthly),
        "MEDIUM": sum(x["MEDIUM"] for x in monthly),
        "LOW": sum(x["LOW"] for x in monthly),
    }
    return {"year": target_year, "priority": priority or "ALL", "totals": totals, "months": monthly}


@router.get("/duplicates")
def get_duplicate_groups(
    current_user: User = Depends(require_role(["admin", "officer"])),
    db: Session = Depends(get_db),
):
    q = db.query(DuplicateGroup)
    if current_user.role == "officer":
        off = db.query(Officer).filter(Officer.user_id == current_user.id).first()
        dept = db.query(Department).filter(Department.id == off.department_id).first() if off else None
        if not dept:
            return []
        q = q.filter(DuplicateGroup.department_name == dept.name)

    groups = q.order_by(DuplicateGroup.total_reports.desc(), DuplicateGroup.created_at.desc()).all()
    results = []
    for g in groups:
        members = db.query(Complaint).filter(Complaint.duplicate_group_id == g.id).order_by(Complaint.created_at.asc()).all()
        if len(members) <= 1:
            continue
        master = members[0]
        sla = db.query(SLARecord).filter(SLARecord.complaint_id == master.id).first()
        results.append({
            "group_id": g.id,
            "group_code": g.group_code,
            "master_complaint_id": master.complaint_code,
            "problem_description": master.title,
            "location": f"{g.area}, {g.district}",
            "department": g.department_name,
            "total_reports": len(members),
            "urgency_level": master.priority,
            "status": master.status,
            "sla_deadline": sla.due_at if sla else None,
            "complaints": [
                {
                    "complaint_code": m.complaint_code,
                    "title": m.title,
                    "detected_language": m.detected_language,
                    "priority": m.priority,
                    "status": m.status,
                    "created_at": m.created_at,
                }
                for m in members
            ],
        })
    return results


@router.post("/duplicates/{complaint_code}/separate")
def separate_duplicate_complaint(
    complaint_code: str,
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db),
):
    c = db.query(Complaint).filter(Complaint.complaint_code == complaint_code.strip().upper()).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found")
    old_grp = db.query(DuplicateGroup).filter(DuplicateGroup.id == c.duplicate_group_id).first()
    if old_grp and old_grp.total_reports > 1:
        old_grp.total_reports -= 1
    new_grp = DuplicateGroup(
        group_code=f"GRP-{uuid.uuid4().hex[:8].upper()}",
        department_name=c.assigned_department,
        district=c.district,
        area=c.area,
        total_reports=1,
    )
    db.add(new_grp)
    db.flush()
    c.duplicate_group_id = new_grp.id
    db.add(AuditLog(
        user_id=current_user.id,
        action="DUPLICATE_SEPARATED",
        target_type="complaint",
        target_id=c.complaint_code,
        details=f"Separated into {new_grp.group_code}",
    ))
    db.commit()
    return {"complaint_code": c.complaint_code, "new_group_code": new_grp.group_code}


@router.get("/ai-corrections")
def list_ai_corrections(
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db),
):
    rows = db.query(AICorrection).order_by(AICorrection.created_at.desc()).limit(100).all()
    return [
        {
            "id": r.id,
            "complaint_id": r.complaint_id,
            "original_department": r.original_department,
            "original_urgency": r.original_urgency,
            "corrected_department": r.corrected_department,
            "corrected_urgency": r.corrected_urgency,
            "corrected_subcategory": r.corrected_subcategory,
            "correction_reason": r.correction_reason,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.post("/ai-corrections/{complaint_code}")
def save_ai_correction(
    complaint_code: str,
    payload: dict,
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db),
):
    c = db.query(Complaint).filter(Complaint.complaint_code == complaint_code.strip().upper()).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found")

    corr_dept = payload.get("corrected_department") or c.assigned_department
    corr_urg = payload.get("corrected_urgency") or c.priority
    corr_sub = payload.get("corrected_subcategory") or c.predicted_subcategory
    corr_status = payload.get("corrected_status") or c.status
    reason = payload.get("correction_reason") or "Admin AI prediction correction"

    corr = AICorrection(
        complaint_id=c.id,
        original_department=c.predicted_department,
        original_urgency=c.priority,
        original_subcategory=c.predicted_subcategory,
        corrected_department=corr_dept,
        corrected_urgency=corr_urg,
        corrected_subcategory=corr_sub,
        correction_reason=reason,
        corrected_by_user_id=current_user.id,
    )
    db.add(corr)
    old_dept = c.assigned_department
    c.assigned_department = corr_dept
    c.priority = corr_urg
    c.status = corr_status
    if old_dept != corr_dept:
        db.add(RoutingHistory(
            complaint_id=c.id,
            from_department=old_dept,
            to_department=corr_dept,
            reason=reason,
            routed_by_user_id=current_user.id,
        ))
    db.add(AuditLog(
        user_id=current_user.id,
        action="AI_CORRECTION",
        target_type="complaint",
        target_id=c.complaint_code,
        details=f"{corr.original_department}/{corr.original_urgency} -> {corr_dept}/{corr_urg}/{corr_status}: {reason}",
    ))
    db.commit()
    return {
        "complaint_code": c.complaint_code,
        "corrected_department": corr_dept,
        "corrected_urgency": corr_urg,
        "corrected_subcategory": corr_sub,
        "corrected_status": corr_status,
    }


@router.get("/sla-performance")
def get_sla_performance(
    current_user: User = Depends(require_role(["admin", "officer"])),
    db: Session = Depends(get_db),
):
    slas = db.query(SLARecord).all()
    total = len(slas)
    met = sum(1 for s in slas if s.status == "Met")
    breached = sum(1 for s in slas if s.status in ("SLA Breached", "Overdue"))
    due_soon = sum(1 for s in slas if s.status in ("Due Soon", "At Risk"))
    on_track = sum(1 for s in slas if s.status == "On Track")

    dept_perf = {}
    for c in db.query(Complaint).all():
        d = c.assigned_department
        if d not in dept_perf:
            dept_perf[d] = {"department": d, "total": 0, "resolved": 0, "breached": 0}
        dept_perf[d]["total"] += 1
        if c.status == "Resolved":
            dept_perf[d]["resolved"] += 1
        sla = db.query(SLARecord).filter(SLARecord.complaint_id == c.id).first()
        if sla and sla.status in ("SLA Breached", "Overdue"):
            dept_perf[d]["breached"] += 1

    return {
        "total_complaints": total,
        "resolved_within_sla": met,
        "sla_breached": breached,
        "due_soon": due_soon,
        "on_track": on_track,
        "department_performance": list(dept_perf.values()),
    }


@router.get("/predictive-analytics")
def get_predictive_analytics(
    current_user: User = Depends(require_role(["admin", "officer"])),
    db: Session = Depends(get_db),
):
    rows = db.query(Complaint).all()
    if len(rows) < 3:
        return {"sufficient_data": False, "message": "Insufficient historical data for reliable predictions.", "predictions": []}

    dept_counts = {}
    area_counts = {}
    for c in rows:
        dept_counts[c.assigned_department] = dept_counts.get(c.assigned_department, 0) + 1
        loc = f"{c.area}, {c.district}"
        area_counts[loc] = area_counts.get(loc, 0) + 1

    dept_predictions = [
        {
            "department": d,
            "actual_count": cnt,
            "predicted_7d": max(1, round(cnt * 0.35)),
            "predicted_30d": max(2, round(cnt * 1.25)),
            "confidence": 0.78,
            "is_prediction": True,
        }
        for d, cnt in sorted(dept_counts.items(), key=lambda x: x[1], reverse=True)
    ]
    top_areas = [
        {"location": loc, "actual_count": cnt, "recommendation": "Schedule preventive maintenance" if cnt >= 2 else "Monitor"}
        for loc, cnt in sorted(area_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    ]
    return {
        "sufficient_data": True,
        "total_historical": len(rows),
        "department_predictions": dept_predictions,
        "preventive_maintenance_areas": top_areas,
    }


@router.get("/officer-workload")
def get_officer_workload(
    current_user: User = Depends(require_role(["admin", "officer"])),
    db: Session = Depends(get_db),
):
    officers = db.query(Officer).all()
    res = []
    for o in officers:
        u = db.query(User).filter(User.id == o.user_id).first()
        d = db.query(Department).filter(Department.id == o.department_id).first()
        pending = db.query(Complaint).filter(Complaint.assigned_officer_id == o.id, Complaint.status == "Pending").count()
        active = db.query(Complaint).filter(Complaint.assigned_officer_id == o.id, Complaint.status == "Processing").count()
        resolved = db.query(Complaint).filter(Complaint.assigned_officer_id == o.id, Complaint.status == "Resolved").count()
        res.append({
            "officer_id": o.id,
            "name": u.full_name if u else "Officer",
            "department": d.name if d else "Unknown",
            "pending": pending,
            "active": active,
            "resolved": resolved,
        })
    return res


@router.get("/satisfaction-scores")
def get_satisfaction_scores(
    current_user: User = Depends(require_role(["admin", "officer"])),
    db: Session = Depends(get_db),
):
    fbs = db.query(Feedback).all()
    by_dept = {}
    for f in fbs:
        c = db.query(Complaint).filter(Complaint.id == f.complaint_id).first()
        dept = c.assigned_department if c else "Other"
        by_dept.setdefault(dept, []).append(f.rating)
    return [
        {
            "department": d,
            "avg_rating": round(sum(vals) / len(vals), 2),
            "total_reviews": len(vals),
            "low_satisfaction": (sum(vals) / len(vals)) < 3.0,
        }
        for d, vals in by_dept.items()
    ]


@router.get("/emergency-alerts")
def get_emergency_alerts(
    current_user: User = Depends(require_role(["admin", "officer"])),
    db: Session = Depends(get_db),
):
    rows = db.query(Complaint).filter(Complaint.priority == "CRITICAL").order_by(Complaint.created_at.desc()).limit(50).all()
    return [
        {
            "complaint_code": c.complaint_code,
            "title": c.title,
            "location": f"{c.area}, {c.district}",
            "department": c.assigned_department,
            "status": c.status,
            "created_at": c.created_at,
        }
        for c in rows
    ]


@router.get("/public-transparency")
def get_public_transparency(db: Session = Depends(get_db)):
    """Publicly accessible aggregated statistics (no citizen PII)."""
    rows = db.query(Complaint).all()
    total = len(rows)
    resolved = sum(1 for c in rows if c.status == "Resolved")
    pending = total - resolved
    by_area = {}
    for c in rows:
        k = f"{c.area}, {c.district}"
        if k not in by_area:
            by_area[k] = {"location": k, "total": 0, "resolved": 0, "pending": 0}
        by_area[k]["total"] += 1
        if c.status == "Resolved":
            by_area[k]["resolved"] += 1
        else:
            by_area[k]["pending"] += 1
    return {
        "total_complaints": total,
        "resolved_complaints": resolved,
        "pending_complaints": pending,
        "resolution_rate_pct": round((resolved / total * 100.0), 1) if total > 0 else 0.0,
        "area_breakdown": list(by_area.values())[:20],
    }


@router.get("/evaluation")
def get_evaluation_reports():
    reports_dir = Path(settings.REPORTS_DIR)
    cls_path = reports_dir / "classification_evaluation.json"
    dup_path = reports_dir / "duplicate_evaluation.json"
    return {
        "classification": json.loads(cls_path.read_text(encoding="utf-8")) if cls_path.exists() else None,
        "duplicate_detection": json.loads(dup_path.read_text(encoding="utf-8")) if dup_path.exists() else None,
    }
