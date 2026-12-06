from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}

class Practice(BaseModel):
    id: int
    title: str
    description: str

practices_db = [
    {"id": 1, "title": "Решение кейса по робототехнике", "description": "Описание практики с AtomSkills 2024"}
]

@app.get("/practices", response_model=List[Practice])
async def get_practices():
    return practices_db

@app.post("/practices")
async def create_practice(practice: Practice):
    practices_db.append(practice.model_dump())
    return {"message": "Практика успешно добавлена!", "practice": practice}