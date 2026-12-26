
from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.models import User, Workspace
from app.schemas.schemas import LoginRequest, Token, UserCreate, UserOut
from app.core.security import verify_password, get_password_hash, create_access_token, get_current_user

router = APIRouter(prefix='/auth', tags=['auth'])


@router.post('/register', response_model=UserOut)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail='Email already registered')
    user = User(email=payload.email, hashed_password=get_password_hash(payload.password), full_name=payload.full_name, role='user')
    db.add(user)
    db.commit()
    db.refresh(user)
    # create default workspace
    ws = Workspace(name='My Workspace', owner_id=user.id)
    db.add(ws)
    db.commit()
    return user


@router.post('/login', response_model=Token)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail='Invalid credentials')
    token = create_access_token({'sub': str(user.id), 'email': user.email, 'role': user.role})
    return Token(access_token=token)


@router.get('/me', response_model=UserOut)
def me(user=Depends(get_current_user)):
    return user
