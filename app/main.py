from pathlib import Path
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from app import auth, models, schemas
from app.config import get_settings
from app.database import Base, engine

app = FastAPI(title="Reports API")

# CORS для фронтенда
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.on_event("startup")
def startup():
    settings = get_settings()
    if settings.database_url.startswith("sqlite"):
        Path("data").mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    with next(auth.get_db()) as db:
        seed_admin(db)


def seed_admin(db: Session):
    settings = get_settings()
    if not settings.admin_username or not settings.admin_password:
        return
    exists = db.query(models.User).filter(models.User.username == settings.admin_username).first()
    if exists:
        return
    admin = models.User(
        username=settings.admin_username,
        hashed_password=auth.hash_password(settings.admin_password),
        role="admin",
    )
    db.add(admin)
    db.commit()


@app.post("/auth/register", response_model=schemas.UserRead)
def register(user_in: schemas.UserCreate, db: Session = Depends(auth.get_db)):
    # Регистрация нового пользователя со ролью staff
    existing = db.query(models.User).filter(models.User.username == user_in.username).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User exists")
    user = models.User(
        username=user_in.username,
        hashed_password=auth.hash_password(user_in.password),
        role="staff",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.post("/auth/login", response_model=schemas.Token)
def login(user_in: schemas.UserLogin, db: Session = Depends(auth.get_db)):
    # Логин и получение JWT токена
    user = db.query(models.User).filter(models.User.username == user_in.username).first()
    if not user or not auth.verify_password(user_in.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Bad credentials")
    token = auth.create_access_token(str(user.id))
    return schemas.Token(access_token=token)


@app.get("/auth/me", response_model=schemas.UserRead)
def read_me(current_user: models.User = Depends(auth.get_current_user)):
    # Получение текущего пользователя по JWT
    return current_user


@app.post("/reports", response_model=schemas.ReportRead, status_code=status.HTTP_201_CREATED)
def create_report(
    report_in: schemas.ReportCreate,
    db: Session = Depends(auth.get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    # Создание отчета с проверкой пустого сообщения
    if not report_in.message.strip():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Empty message")
    report = models.Report(
        category=report_in.category,
        message=report_in.message,
        user_id=current_user.id,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@app.get("/reports", response_model=list[schemas.ReportRead])
def list_reports(
    db: Session = Depends(auth.get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    # Получение отчетов: admin видит все, staff только свои
    query = db.query(models.Report)
    if current_user.role != "admin":
        query = query.filter(models.Report.user_id == current_user.id)
    reports = query.order_by(models.Report.created_at.desc()).all()
    return reports


