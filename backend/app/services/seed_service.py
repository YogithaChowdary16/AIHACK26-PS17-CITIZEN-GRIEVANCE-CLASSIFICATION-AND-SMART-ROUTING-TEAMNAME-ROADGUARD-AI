"""
Database Seeding Service for SmartGrievance AI.
Creates departments, demo admin, demo officers, and demo citizen accounts.
"""
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.core.security import get_password_hash
from app.models.models import User, Department, Officer, Citizen, Complaint, SLARecord

DEPARTMENTS = [
    ("Municipal", "Roads, potholes, garbage collection, streetlights, and drainage", 72),
    ("Water", "Water leakage, water shortage, and contaminated water", 48),
    ("Electricity", "Power cuts, electrical hazards, damaged poles and transformers", 24),
    ("Health", "Public health hazards and sanitation risks", 24),
    ("Pollution Control", "Air, water, and environmental pollution", 24),
    ("Police", "Public safety emergencies, suspicious activities, harassment, traffic nuisance", 24),
    ("Other", "Manual triage and general civic inquiries", 168),
]


def seed_database(db: Session):
    # 1. Seed Departments
    dept_map = {}
    for name, desc, sla_h in DEPARTMENTS:
        dept = db.query(Department).filter(Department.name == name).first()
        if not dept:
            dept = Department(name=name, description=desc, default_sla_hours=sla_h)
            db.add(dept)
            db.flush()
        dept_map[name] = dept

    # 2. Seed Demo Admin
    admin_email = "admin@smartgrievance.gov.in"
    if not db.query(User).filter(User.email == admin_email).first():
        db.add(User(
            email=admin_email,
            full_name="System Administrator",
            hashed_password=get_password_hash("Admin@123"),
            role="admin",
        ))

    # 3. Seed Demo Officers (one per department)
    officer_depts = [
        ("Municipal", "officer.municipal@smartgrievance.gov.in"),
        ("Water", "officer.water@smartgrievance.gov.in"),
        ("Electricity", "officer.electricity@smartgrievance.gov.in"),
        ("Health", "officer.health@smartgrievance.gov.in"),
        ("Pollution Control", "officer.pollution@smartgrievance.gov.in"),
        ("Police", "officer.police@smartgrievance.gov.in"),
        ("Other", "officer.other@smartgrievance.gov.in"),
    ]
    for dept_name, email in officer_depts:
        if not db.query(User).filter(User.email == email).first():
            u = User(
                email=email,
                full_name=f"{dept_name} Nodal Officer",
                hashed_password=get_password_hash("Officer@123"),
                role="officer",
            )
            db.add(u)
            db.flush()
            db.add(Officer(
                user_id=u.id,
                department_id=dept_map[dept_name].id,
                district="All",
                badge_number=f"OFF-{dept_name[:3].upper()}-01",
            ))

    # 4. Seed Demo Citizen
    cit_email = "citizen@example.com"
    if not db.query(User).filter(User.email == cit_email).first():
        u = User(
            email=cit_email,
            full_name="Ravi Kumar",
            hashed_password=get_password_hash("Citizen@123"),
            role="citizen",
        )
        db.add(u)
        db.flush()
        db.add(Citizen(user_id=u.id, phone="9876543210", district="Vijayawada", area="Benz Circle"))

    db.commit()

    # 5. Seed demo complaints if database has none (clearly marked is_synthetic=1)
    if db.query(Complaint).count() == 0:
        now = datetime.now(timezone.utc)
        demo_items = [
            ("GRV-0001", "Large potholes on Benz Circle main road", "Deep potholes causing traffic jams daily.", "Vijayawada", "Benz Circle", 16.5062, 80.6480, "Municipal", "Road damage and potholes", "MEDIUM", 55, "Pending", 0),
            ("GRV-0002", "Live electric wire snapped near school", "High voltage wire fell on road, immediate danger.", "Vijayawada", "Patamata", 16.4950, 80.6650, "Electricity", "Electrical hazards", "HIGH", 90, "Processing", 30),
            ("GRV-0003", "Contaminated tap water in Brodipet", "Foul-smelling muddy water causing fever.", "Guntur", "Brodipet", 16.3067, 80.4365, "Water", "Contaminated water", "HIGH", 80, "Pending", 60),
            ("GRV-0004", "Garbage not collected for 4 days", "Overflowing dustbins near MVP Colony.", "Visakhapatnam", "MVP Colony", 17.7413, 83.3340, "Municipal", "Garbage collection", "MEDIUM", 48, "Resolved", 90),
            ("GRV-0005", "Streetlights off in Madhapur", "All streetlights off at night.", "Hyderabad", "Madhapur", 17.4486, 78.3908, "Municipal", "Streetlights", "MEDIUM", 45, "Resolved", 120),
            ("GRV-0006", "Dengue mosquito breeding in stagnant water", "Urgent fogging needed near Korlagunta.", "Tirupati", "Korlagunta", 13.6288, 79.4192, "Health", "Public health hazards", "HIGH", 75, "Processing", 150),
        ]
        for code, title, desc, dist, area, lat, lon, dept, subcat, prio, score, status, days_ago in demo_items:
            created = now - timedelta(days=days_ago)
            c = Complaint(
                complaint_code=code,
                title=title,
                description=desc,
                district=dist,
                area=area,
                latitude=lat,
                longitude=lon,
                detected_language="en",
                predicted_department=dept,
                predicted_subcategory=subcat,
                confidence=0.92,
                ai_explanation=f"Classified as {dept} ({subcat})",
                assigned_department=dept,
                urgency_score=score,
                priority=prio,
                urgency_reason=f"Priority {prio} ({score}/100)",
                status=status,
                is_synthetic=1,
                ack_en=f"Your complaint {code} has been registered and forwarded to {dept}.",
                ack_te=f"మీ ఫిర్యాదు {code} నమోదు చేయబడింది మరియు {dept} శాఖకు పంపబడింది.",
                created_at=created,
            )
            db.add(c)
            db.flush()
            sla_h = 24 if prio == "HIGH" else 72
            db.add(SLARecord(
                complaint_id=c.id,
                sla_hours=sla_h,
                due_at=created + timedelta(hours=sla_h),
                status="Met" if status == "Resolved" else "On Track",
            ))
        db.commit()
