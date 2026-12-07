from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel
#from typing import List
#app = FastAPI()
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, declarative_base, Session

SQLALCHEMY_DATABASE_URL = "sqlite:///./practice.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class PracticeDB(Base):
    __tablename__ = "practices"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    description = Column(String)

class PracticeCreate(BaseModel):
    title: str
    description: str

app = FastAPI()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
async def root():
    return {"message": "Платформа практик работает!"}

@app.get("/practices")
def get_practices(db: Session = Depends(get_db)):
    practices = db.query(PracticeDB).all()
    return practices

@app.post("/practices")
def create_practice(practice: PracticeCreate, db: Session = Depends(get_db)):
    new_practice = PracticeDB(title=practice.title, description=practice.description)
    db.add(new_practice)
    db.commit()
    db.refresh(new_practice)  #id от базы
    return {"message": "Практика сохранена в базу", "practice": new_practice}

Base.metadata.create_all(bind=engine)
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