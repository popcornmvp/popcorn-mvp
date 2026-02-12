from __future__ import annotations

import datetime as dt
from typing import List, Optional, Literal, Dict, Any

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field

from jose import jwt, JWTError
from passlib.context import CryptContext

from sqlalchemy import (
    create_engine,
    Integer,
    String,
    DateTime,
    Boolean,
    ForeignKey,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
    sessionmaker,
    Session,
)

# -----------------------------
# Config
# -----------------------------

SECRET_KEY = "dev-secret-change-me"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

DB_URL = "sqlite:///./popcorn.db"

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


# -----------------------------
# DB
# -----------------------------

class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    username: Mapped[str] = mapped_column(String, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String)

    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=lambda: dt.datetime.utcnow())

    # Verification / trust
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    phone_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    id_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    liveness_verified: Mapped[bool] = mapped_column(Boolean, default=False)

    # Profile basics
    display_name: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    # Film taste (stored as JSON-ish comma strings for MVP)
    fav_genres: Mapped[str] = mapped_column(String, default="")
    fav_actors: Mapped[str] = mapped_column(String, default="")
    fav_directors: Mapped[str] = mapped_column(String, default="")
    fav_movies: Mapped[str] = mapped_column(String, default="")

    likes_sent: Mapped[List[Like]] = relationship(back_populates="from_user", foreign_keys="Like.from_user_id")  # type: ignore
    likes_received: Mapped[List[Like]] = relationship(back_populates="to_user", foreign_keys="Like.to_user_id")  # type: ignore


class Like(Base):
    __tablename__ = "likes"
    __table_args__ = (UniqueConstraint("from_user_id", "to_user_id", name="uq_like"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    from_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    to_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    is_like: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=lambda: dt.datetime.utcnow())

    from_user: Mapped[User] = relationship(back_populates="likes_sent", foreign_keys=[from_user_id])
    to_user: Mapped[User] = relationship(back_populates="likes_received", foreign_keys=[to_user_id])


class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (UniqueConstraint("user_a_id", "user_b_id", name="uq_match"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_a_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    user_b_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=lambda: dt.datetime.utcnow())


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id"), index=True)
    sender_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=lambda: dt.datetime.utcnow())


class Meetup(Base):
    __tablename__ = "meetups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    mode: Mapped[str] = mapped_column(String)  # dating | group | family
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    title: Mapped[str] = mapped_column(String)
    movie_title: Mapped[str] = mapped_column(String)
    theater_name: Mapped[str] = mapped_column(String)
    city: Mapped[str] = mapped_column(String)
    start_time_iso: Mapped[str] = mapped_column(String)

    capacity: Mapped[int] = mapped_column(Integer, default=2)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=lambda: dt.datetime.utcnow())


class MeetupRsvp(Base):
    __tablename__ = "meetup_rsvps"
    __table_args__ = (UniqueConstraint("meetup_id", "user_id", name="uq_rsvp"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    meetup_id: Mapped[int] = mapped_column(ForeignKey("meetups.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String, default="going")  # going | canceled
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=lambda: dt.datetime.utcnow())


engine = create_engine(DB_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# -----------------------------
# Schemas
# -----------------------------

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=24)
    password: str = Field(min_length=6, max_length=128)


class UserPublic(BaseModel):
    id: int
    username: str
    display_name: Optional[str]
    bio: Optional[str]
    city: Optional[str]

    fav_genres: List[str]
    fav_actors: List[str]
    fav_directors: List[str]
    fav_movies: List[str]

    verification_level: int


class ProfileUpdate(BaseModel):
    display_name: Optional[str] = None
    bio: Optional[str] = None
    city: Optional[str] = None

    fav_genres: List[str] = Field(default_factory=list, max_length=3)
    fav_actors: List[str] = Field(default_factory=list, max_length=3)
    fav_directors: List[str] = Field(default_factory=list, max_length=3)
    fav_movies: List[str] = Field(default_factory=list, max_length=3)


class VerificationUpdate(BaseModel):
    email_verified: Optional[bool] = None
    phone_verified: Optional[bool] = None
    id_verified: Optional[bool] = None
    liveness_verified: Optional[bool] = None


class MatchCandidate(BaseModel):
    user: UserPublic
    score: float


class LikeRequest(BaseModel):
    to_user_id: int
    is_like: bool


class MessageCreate(BaseModel):
    match_id: int
    body: str = Field(min_length=1, max_length=1000)


class MessageOut(BaseModel):
    id: int
    match_id: int
    sender_user_id: int
    body: str
    created_at: str


class MeetupCreate(BaseModel):
    mode: Literal["dating", "group", "family"]
    title: str = Field(min_length=3, max_length=80)
    movie_title: str = Field(min_length=1, max_length=120)
    theater_name: str = Field(min_length=1, max_length=120)
    city: str = Field(min_length=1, max_length=120)
    start_time_iso: str = Field(min_length=10, max_length=40)
    capacity: int = Field(default=2, ge=2, le=30)


class MeetupOut(BaseModel):
    id: int
    mode: str
    title: str
    movie_title: str
    theater_name: str
    city: str
    start_time_iso: str
    capacity: int
    going_count: int
    created_by_user_id: int


# -----------------------------
# Auth helpers
# -----------------------------

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[dt.timedelta] = None) -> str:
    to_encode = data.copy()
    expire = dt.datetime.utcnow() + (expires_delta or dt.timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_user_by_username(db: Session, username: str) -> Optional[User]:
    return db.query(User).filter(User.username == username).first()


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()


def verification_level(u: User) -> int:
    # 0: none, 1: email, 2: email+phone, 3: +ID, 4: +liveness
    lvl = 0
    if u.email_verified:
        lvl = 1
    if u.email_verified and u.phone_verified:
        lvl = 2
    if u.email_verified and u.phone_verified and u.id_verified:
        lvl = 3
    if u.email_verified and u.phone_verified and u.id_verified and u.liveness_verified:
        lvl = 4
    return lvl


def parse_list(csv: str) -> List[str]:
    if not csv:
        return []
    return [x.strip() for x in csv.split("|") if x.strip()]


def to_csv(items: List[str]) -> str:
    return "|".join([x.strip() for x in items if x.strip()])


def user_public(u: User) -> UserPublic:
    return UserPublic(
        id=u.id,
        username=u.username,
        display_name=u.display_name,
        bio=u.bio,
        city=u.city,
        fav_genres=parse_list(u.fav_genres),
        fav_actors=parse_list(u.fav_actors),
        fav_directors=parse_list(u.fav_directors),
        fav_movies=parse_list(u.fav_movies),
        verification_level=verification_level(u),
    )


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = get_user_by_username(db, username)
    if user is None:
        raise credentials_exception
    return user


# -----------------------------
# Matching logic (taste similarity)
# -----------------------------

def jaccard(a: List[str], b: List[str]) -> float:
    sa, sb = set([x.lower() for x in a]), set([x.lower() for x in b])
    if not sa and not sb:
        return 0.0
    inter = len(sa.intersection(sb))
    union = len(sa.union(sb))
    return inter / union if union else 0.0


def compatibility_score(a: User, b: User) -> float:
    a_gen, b_gen = parse_list(a.fav_genres), parse_list(b.fav_genres)
    a_mov, b_mov = parse_list(a.fav_movies), parse_list(b.fav_movies)
    a_act, b_act = parse_list(a.fav_actors), parse_list(b.fav_actors)
    a_dir, b_dir = parse_list(a.fav_directors), parse_list(b.fav_directors)

    score = (
        0.30 * jaccard(a_gen, b_gen)
        + 0.30 * jaccard(a_mov, b_mov)
        + 0.20 * jaccard(a_act, b_act)
        + 0.20 * jaccard(a_dir, b_dir)
    )
    # small boost if both are highly verified
    score += 0.02 * min(verification_level(a), verification_level(b))
    return round(score * 100.0, 2)


# -----------------------------
# App
# -----------------------------

app = FastAPI(title="Popcorn-ish MVP (Movie Lovers Match)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    init_db()


@app.get("/")
def root() -> Dict[str, str]:
    return {"status": "ok", "app": "popcorn_mvp"}


# -----------------------------
# Auth
# -----------------------------

@app.post("/auth/register", response_model=UserPublic)
def register(payload: UserCreate, db: Session = Depends(get_db)) -> UserPublic:
    if get_user_by_email(db, payload.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    if get_user_by_username(db, payload.username):
        raise HTTPException(status_code=400, detail="Username already taken")

    u = User(
        email=str(payload.email).lower(),
        username=payload.username.lower(),
        password_hash=get_password_hash(payload.password),
        display_name=payload.username,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return user_public(u)


@app.post("/auth/token", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)) -> Token:
    user = get_user_by_username(db, form_data.username.lower())
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    token = create_access_token({"sub": user.username})
    return Token(access_token=token)


# -----------------------------
# Profile & verification
# -----------------------------

@app.get("/me", response_model=UserPublic)
def me(current: User = Depends(get_current_user)) -> UserPublic:
    return user_public(current)


@app.put("/me/profile", response_model=UserPublic)
def update_profile(
    payload: ProfileUpdate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> UserPublic:
    if payload.display_name is not None:
        current.display_name = payload.display_name
    if payload.bio is not None:
        current.bio = payload.bio
    if payload.city is not None:
        current.city = payload.city

    # Clamp to 3 each for MVP onboarding
    current.fav_genres = to_csv(payload.fav_genres[:3])
    current.fav_actors = to_csv(payload.fav_actors[:3])
    current.fav_directors = to_csv(payload.fav_directors[:3])
    current.fav_movies = to_csv(payload.fav_movies[:3])

    db.add(current)
    db.commit()
    db.refresh(current)
    return user_public(current)


@app.put("/me/verification", response_model=UserPublic)
def update_verification(
    payload: VerificationUpdate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> UserPublic:
    # MVP: user can flip switches. In a real app, this is controlled by providers/admin.
    for field in ["email_verified", "phone_verified", "id_verified", "liveness_verified"]:
        val = getattr(payload, field)
        if val is not None:
            setattr(current, field, bool(val))

    db.add(current)
    db.commit()
    db.refresh(current)
    return user_public(current)


# -----------------------------
# Matching & likes
# -----------------------------

@app.get("/matches/candidates", response_model=List[MatchCandidate])
def get_candidates(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
    limit: int = 25,
) -> List[MatchCandidate]:
    # Exclude self and anyone already rated by current
    rated_ids = {
        x.to_user_id
        for x in db.query(Like).filter(Like.from_user_id == current.id).all()
    }
    users = db.query(User).filter(User.id != current.id).all()

    candidates: List[MatchCandidate] = []
    for u in users:
        if u.id in rated_ids:
            continue
        score = compatibility_score(current, u)
        candidates.append(MatchCandidate(user=user_public(u), score=score))

    candidates.sort(key=lambda x: x.score, reverse=True)
    return candidates[: max(1, min(limit, 100))]


@app.post("/matches/like")
def like_user(
    payload: LikeRequest,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> Dict[str, Any]:
    if payload.to_user_id == current.id:
        raise HTTPException(status_code=400, detail="Cannot like yourself")

    other = db.query(User).filter(User.id == payload.to_user_id).first()
    if not other:
        raise HTTPException(status_code=404, detail="User not found")

    # upsert like
    existing = (
        db.query(Like)
        .filter(Like.from_user_id == current.id, Like.to_user_id == other.id)
        .first()
    )
    if existing:
        existing.is_like = payload.is_like
        db.add(existing)
    else:
        db.add(Like(from_user_id=current.id, to_user_id=other.id, is_like=payload.is_like))

    db.commit()

    # if mutual like, create match
    mutual = (
        db.query(Like)
        .filter(Like.from_user_id == other.id, Like.to_user_id == current.id, Like.is_like == True)
        .first()
    )

    created_match_id: Optional[int] = None
    if payload.is_like and mutual:
        a, b = sorted([current.id, other.id])
        match = db.query(Match).filter(Match.user_a_id == a, Match.user_b_id == b).first()
        if not match:
            match = Match(user_a_id=a, user_b_id=b)
            db.add(match)
            db.commit()
            db.refresh(match)
        created_match_id = match.id

    return {"ok": True, "mutual_match_id": created_match_id}


@app.get("/matches", response_model=List[Dict[str, Any]])
def list_matches(db: Session = Depends(get_db), current: User = Depends(get_current_user)) -> List[Dict[str, Any]]:
    matches = (
        db.query(Match)
        .filter((Match.user_a_id == current.id) | (Match.user_b_id == current.id))
        .order_by(Match.created_at.desc())
        .all()
    )

    out: List[Dict[str, Any]] = []
    for m in matches:
        other_id = m.user_b_id if m.user_a_id == current.id else m.user_a_id
        other = db.query(User).filter(User.id == other_id).first()
        if not other:
            continue
        out.append(
            {
                "match_id": m.id,
                "other_user": user_public(other),
                "created_at": m.created_at.isoformat() + "Z",
            }
        )
    return out


# -----------------------------
# Messaging (gated)
# -----------------------------

@app.post("/messages", response_model=MessageOut)
def send_message(
    payload: MessageCreate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> MessageOut:
    lvl = verification_level(current)
    if lvl < 2:
        raise HTTPException(status_code=403, detail="Messaging requires verification level 2 (email + phone).")

    match = db.query(Match).filter(Match.id == payload.match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    if current.id not in [match.user_a_id, match.user_b_id]:
        raise HTTPException(status_code=403, detail="Not your match")

    msg = Message(match_id=match.id, sender_user_id=current.id, body=payload.body)
    db.add(msg)
    db.commit()
    db.refresh(msg)

    return MessageOut(
        id=msg.id,
        match_id=msg.match_id,
        sender_user_id=msg.sender_user_id,
        body=msg.body,
        created_at=msg.created_at.isoformat() + "Z",
    )


@app.get("/messages/{match_id}", response_model=List[MessageOut])
def list_messages(
    match_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> List[MessageOut]:
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    if current.id not in [match.user_a_id, match.user_b_id]:
        raise HTTPException(status_code=403, detail="Not your match")

    msgs = (
        db.query(Message)
        .filter(Message.match_id == match_id)
        .order_by(Message.created_at.asc())
        .all()
    )
    return [
        MessageOut(
            id=m.id,
            match_id=m.match_id,
            sender_user_id=m.sender_user_id,
            body=m.body,
            created_at=m.created_at.isoformat() + "Z",
        )
        for m in msgs
    ]


# -----------------------------
# Meetups (dating/group/family)
# -----------------------------

@app.post("/meetups", response_model=MeetupOut)
def create_meetup(
    payload: MeetupCreate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> MeetupOut:
    # Strict gate for in-person meetups
    lvl = verification_level(current)
    if lvl < 3:
        raise HTTPException(status_code=403, detail="Creating/RSVPing to meetups requires verification level 3 (email + phone + ID).")

    m = Meetup(
        mode=payload.mode,
        created_by_user_id=current.id,
        title=payload.title,
        movie_title=payload.movie_title,
        theater_name=payload.theater_name,
        city=payload.city,
        start_time_iso=payload.start_time_iso,
        capacity=payload.capacity,
    )
    db.add(m)
    db.commit()
    db.refresh(m)

    # creator auto-RSVPs
    db.add(MeetupRsvp(meetup_id=m.id, user_id=current.id, status="going"))
    db.commit()

    return meetup_out(db, m)


def meetup_out(db: Session, m: Meetup) -> MeetupOut:
    going = db.query(MeetupRsvp).filter(MeetupRsvp.meetup_id == m.id, MeetupRsvp.status == "going").count()
    return MeetupOut(
        id=m.id,
        mode=m.mode,
        title=m.title,
        movie_title=m.movie_title,
        theater_name=m.theater_name,
        city=m.city,
        start_time_iso=m.start_time_iso,
        capacity=m.capacity,
        going_count=going,
        created_by_user_id=m.created_by_user_id,
    )


@app.get("/meetups", response_model=List[MeetupOut])
def list_meetups(
    mode: Optional[Literal["dating", "group", "family"]] = None,
    city: Optional[str] = None,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> List[MeetupOut]:
    q = db.query(Meetup)
    if mode:
        q = q.filter(Meetup.mode == mode)
    if city:
        q = q.filter(Meetup.city.ilike(f"%{city}%"))

    rows = q.order_by(Meetup.created_at.desc()).limit(200).all()
    return [meetup_out(db, m) for m in rows]


@app.post("/meetups/{meetup_id}/rsvp", response_model=MeetupOut)
def rsvp_meetup(
    meetup_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> MeetupOut:
    lvl = verification_level(current)
    if lvl < 3:
        raise HTTPException(status_code=403, detail="RSVP requires verification level 3 (email + phone + ID).")

    m = db.query(Meetup).filter(Meetup.id == meetup_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Meetup not found")

    going = db.query(MeetupRsvp).filter(MeetupRsvp.meetup_id == meetup_id, MeetupRsvp.status == "going").count()
    if going >= m.capacity:
        raise HTTPException(status_code=409, detail="Meetup is full")

    existing = db.query(MeetupRsvp).filter(MeetupRsvp.meetup_id == meetup_id, MeetupRsvp.user_id == current.id).first()
    if existing:
        existing.status = "going"
        db.add(existing)
    else:
        db.add(MeetupRsvp(meetup_id=meetup_id, user_id=current.id, status="going"))

    db.commit()
    db.refresh(m)
    return meetup_out(db, m)
