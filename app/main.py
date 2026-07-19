from fastapi import FastAPI

from app.database import Base, engine
from app.routers import (
    auth,
    project_members,
    projects,
    tasks,
    users,
)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Project Management API with RBAC",
    description=(
        "Project management system with "
        "Admin, Manager and Member roles"
    ),
    version="1.0.0",
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(projects.router)
app.include_router(
    project_members.router
)
app.include_router(tasks.router)


@app.get("/")
def home():
    return {
        "message": (
            "Project Management API "
            "is running"
        ),
        "swagger": "/docs",
    }


@app.get("/health")
def health():
    return {
        "status": "ok"
    }