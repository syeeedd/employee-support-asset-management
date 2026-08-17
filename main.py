from datetime import datetime, timedelta
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text
from sqlalchemy.orm import declarative_base, sessionmaker, Session

DATABASE_URL = "sqlite:///./support.db"
SECRET_KEY = "change-this-secret-before-production"
ALGORITHM = "HS256"
ACCESS_MINUTES = 120

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2 = OAuth2PasswordBearer(tokenUrl="/token")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String(100))
    email = Column(String(160), unique=True, index=True)
    password = Column(String(255))
    role = Column(String(40), default="admin")

class Ticket(Base):
    __tablename__ = "tickets"
    id = Column(Integer, primary_key=True)
    title = Column(String(200))
    description = Column(Text)
    priority = Column(String(30), default="Medium")
    status = Column(String(30), default="Open")
    requester = Column(String(120))
    created_at = Column(DateTime, default=datetime.utcnow)

class Asset(Base):
    __tablename__ = "assets"
    id = Column(Integer, primary_key=True)
    name = Column(String(150))
    category = Column(String(80))
    serial = Column(String(100), unique=True)
    assigned_to = Column(String(120), default="")
    status = Column(String(40), default="Available")

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Employee Support & Asset Management API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def db():
    session = SessionLocal()
    try: yield session
    finally: session.close()

def seed():
    s = SessionLocal()
    if not s.query(User).first():
        s.add(User(name="Demo Admin", email="admin@example.com",
                   password=pwd.hash("admin123"), role="admin"))
        s.add_all([
            Ticket(title="Laptop not connecting to Wi-Fi", description="Employee cannot access office Wi-Fi.",
                   priority="High", status="Open", requester="Aisha"),
            Ticket(title="Install Office update", description="Install the latest approved Office update.",
                   priority="Medium", status="In Progress", requester="Omar"),
            Ticket(title="Printer not responding", description="Finance printer needs troubleshooting.",
                   priority="Low", status="Resolved", requester="Noor"),
        ])
        s.add_all([
            Asset(name="Dell Latitude 5440", category="Laptop", serial="DL-5440-001", assigned_to="Aisha", status="Assigned"),
            Asset(name="HP LaserJet Pro", category="Printer", serial="HP-LJ-002", assigned_to="Finance", status="Assigned"),
            Asset(name="Zebra PDA Scanner", category="PDA", serial="ZB-PDA-003", assigned_to="", status="Available"),
        ])
        s.commit()
    s.close()
seed()

class TicketIn(BaseModel):
    title: str
    description: str
    priority: str = "Medium"
    status: str = "Open"
    requester: str

class AssetIn(BaseModel):
    name: str
    category: str
    serial: str
    assigned_to: str = ""
    status: str = "Available"

class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    class Config: from_attributes = True

def current_user(token: str = Depends(oauth2), s: Session = Depends(db)):
    credentials_error = HTTPException(status_code=401, detail="Invalid authentication")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        if not email: raise credentials_error
    except JWTError: raise credentials_error
    user = s.query(User).filter(User.email == email).first()
    if not user: raise credentials_error
    return user

@app.post("/token")
def login(form: OAuth2PasswordRequestForm = Depends(), s: Session = Depends(db)):
    user = s.query(User).filter(User.email == form.username).first()
    if not user or not pwd.verify(form.password, user.password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    token = jwt.encode(
        {"sub": user.email, "exp": datetime.utcnow() + timedelta(minutes=ACCESS_MINUTES)},
        SECRET_KEY, algorithm=ALGORITHM
    )
    return {"access_token": token, "token_type": "bearer"}

@app.get("/me", response_model=UserOut)
def me(user=Depends(current_user)): return user

@app.get("/dashboard")
def dashboard(s: Session = Depends(db), user=Depends(current_user)):
    tickets = s.query(Ticket).all()
    assets = s.query(Asset).all()
    return {
        "tickets": len(tickets),
        "open": sum(t.status == "Open" for t in tickets),
        "in_progress": sum(t.status == "In Progress" for t in tickets),
        "resolved": sum(t.status == "Resolved" for t in tickets),
        "assets": len(assets),
        "assigned_assets": sum(a.status == "Assigned" for a in assets),
    }

@app.get("/tickets")
def list_tickets(s: Session = Depends(db), user=Depends(current_user)):
    return s.query(Ticket).order_by(Ticket.id.desc()).all()

@app.post("/tickets")
def create_ticket(item: TicketIn, s: Session = Depends(db), user=Depends(current_user)):
    t = Ticket(**item.model_dump())
    s.add(t); s.commit(); s.refresh(t)
    return t

@app.patch("/tickets/{ticket_id}")
def update_ticket(ticket_id: int, status_value: str, s: Session = Depends(db), user=Depends(current_user)):
    t = s.get(Ticket, ticket_id)
    if not t: raise HTTPException(404, "Ticket not found")
    t.status = status_value
    s.commit(); s.refresh(t)
    return t

@app.get("/assets")
def list_assets(s: Session = Depends(db), user=Depends(current_user)):
    return s.query(Asset).order_by(Asset.id.desc()).all()

@app.post("/assets")
def create_asset(item: AssetIn, s: Session = Depends(db), user=Depends(current_user)):
    if s.query(Asset).filter(Asset.serial == item.serial).first():
        raise HTTPException(400, "Serial number already exists")
    a = Asset(**item.model_dump())
    s.add(a); s.commit(); s.refresh(a)
    return a

@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int, s: Session = Depends(db), user=Depends(current_user)):
    a = s.get(Asset, asset_id)
    if not a: raise HTTPException(404, "Asset not found")
    s.delete(a); s.commit()
    return {"message": "Asset deleted"}
