from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.security import get_password_hash, verify_password, create_access_token, get_current_user
from app.database.session import get_db
from app.models.models import User, Citizen, Officer, Department, AuditLog
from app.schemas.schemas import UserRegister, UserLogin, TokenResponse

router = APIRouter(prefix="/api/auth", tags=["Auth"])


@router.post("/register", response_model=TokenResponse)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    assigned_role = payload.role if payload.role in ("citizen", "officer") else "citizen"
    user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=get_password_hash(payload.password),
        role=assigned_role,
    )
    db.add(user)
    db.flush()
    if assigned_role == "officer":
        dept = db.query(Department).filter(Department.name == (payload.department or "Municipal")).first()
        if not dept:
            dept = db.query(Department).first()
        db.add(Officer(
            user_id=user.id,
            department_id=dept.id,
            district=payload.district or "All",
            badge_number=f"OFF-{user.id:03d}",
        ))
    else:
        citizen = Citizen(
            user_id=user.id,
            phone=payload.phone or "",
            district=payload.district or "Vijayawada",
            area=payload.area or "Benz Circle",
        )
        db.add(citizen)
    db.add(AuditLog(user_id=user.id, action="USER_REGISTER", target_type="user", target_id=str(user.id)))
    db.commit()

    token = create_access_token({"sub": str(user.id), "role": user.role})
    return TokenResponse(access_token=token, role=user.role, full_name=user.full_name, user_id=user.id)


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    token = create_access_token({"sub": str(user.id), "role": user.role})
    return TokenResponse(access_token=token, role=user.role, full_name=user.full_name, user_id=user.id)


@router.get("/me")
def me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
    }
