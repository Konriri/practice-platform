from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
#from typing import List
#app = FastAPI()
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta, timezone

#Безопасность
SECRET_KEY = "atomskills_practice_platform_secMKI"
ALGORITHM = "HS256" #алгоритм для шифрования токенов
ACCESS_TOKEN_EXPIRE_MINUTES = 30 #через сколько повторный вход

#База данных
SQLALCHEMY_DATABASE_URL = "sqlite:///./practice.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

#безопасность паролей
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto") #инструмент для хэширования

def verify_password(plain_password, hashed_password): #сверка паролей
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password): #в хэш
    return pwd_context.hash(password)

class UserDB(Base): #таблица пользователенй
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String, default="участник")

Base.metadata.create_all(bind=engine)

class PracticeDB(Base): #таблица практик
    __tablename__ = "practices"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    description = Column(String)
    author_id = Column(Integer)

#схемы данных
class UserCreate(BaseModel):
    email: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class PracticeCreate(BaseModel):
    title: str
    description: str

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token") #авторизация и jtw дай логин и пароль

#создайтся токен
def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(lambda: SessionLocal())):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Неверные учетные данные",
        headers={"WWW-Authenticate": "Bearer"},
    )
    # Расшифровывается токен, ищем email.
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(UserDB).filter(UserDB.email == email).first() #ищем по почте
    if user is None:
        raise credentials_exception
    return user

app = FastAPI() #инициал FastAPI

def get_db(): #сессии базы данных
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


#ЭНДПОИНТЫ (ТОЧКИ ВХОДА API)
@app.post("/register", response_model=Token) #hегистрация нового пользователя
def register(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(UserDB).filter(UserDB.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email уже зарегистрирован")

    hashed_password = get_password_hash(user.password) #хэшируется пароль +пользователь
    new_user = UserDB(email=user.email, hashed_password=hashed_password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    access_token = create_access_token(data={"sub": new_user.email})
    return {"access_token": access_token, "token_type": "bearer"}


@app.post("/token", response_model=Token) #вход в систему
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(UserDB).filter(UserDB.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Неверный email или пароль")

    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/") #проверка сервака
async def root():
    return {"message": "Платформа практик работает!"}

@app.get("/practices") #получить список всех практик (всем)
def get_practices(db: Session = Depends(get_db)):
    return db.query(PracticeDB).all()

@app.post("/practices") #запостить практику (авторизованным)
def create_practice(
    practice: PracticeCreate,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    new_practice = PracticeDB(
        title=practice.title,
        description=practice.description,
        author_id=current_user.id
    )
    db.add(new_practice)
    db.commit()
    db.refresh(new_practice)
    return {"message": "Практика сохранена", "practice": new_practice}

# возможно пригодится
# class Practice(BaseModel):
#     id: int
#     title: str
#     description: str
#
# practices_db = [
#     {"id": 1, "title": "Решение кейса по робототехнике", "description": "Описание практики с AtomSkills 2024"}
# ]
#
# @app.get("/practices", response_model=List[Practice])
# async def get_practices():
#     return practices_db
#
# @app.post("/practices")
# async def create_practice(practice: Practice):
#     practices_db.append(practice.model_dump())
#     return {"message": "Практика успешно добавлена!", "practice": practice}
#пожалуйста, работай