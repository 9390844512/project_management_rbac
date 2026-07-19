from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import TaskPriority, TaskStatus, UserRole


class UserSignup(BaseModel):
    full_name: str = Field(
        min_length=2,
        max_length=120,
    )

    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=128,
    )


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    role: UserRole
    created_at: datetime


class UserRoleUpdate(BaseModel):
    role: UserRole


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ProjectCreate(BaseModel):
    name: str = Field(
        min_length=2,
        max_length=150,
    )

    description: str | None = Field(
        default=None,
        max_length=2000,
    )


class ProjectUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )

    description: str | None = Field(
        default=None,
        max_length=2000,
    )


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    created_by: int
    created_at: datetime
    updated_at: datetime


class ProjectMemberCreate(BaseModel):
    user_id: int


class ProjectMemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    user_id: int
    joined_at: datetime
    user: UserOut


class TaskCreate(BaseModel):
    title: str = Field(
        min_length=2,
        max_length=180,
    )

    description: str | None = Field(
        default=None,
        max_length=3000,
    )

    status: TaskStatus = TaskStatus.PENDING

    priority: TaskPriority = TaskPriority.MEDIUM

    due_date: date | None = None

    assigned_to: int

    project_id: int


class TaskUpdate(BaseModel):
    title: str | None = Field(
        default=None,
        min_length=2,
        max_length=180,
    )

    description: str | None = Field(
        default=None,
        max_length=3000,
    )

    status: TaskStatus | None = None

    priority: TaskPriority | None = None

    due_date: date | None = None

    assigned_to: int | None = None


class TaskStatusUpdate(BaseModel):
    status: TaskStatus


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    due_date: date | None
    assigned_to: int
    project_id: int
    created_by: int
    created_at: datetime
    updated_at: datetime


class ProjectAnalytics(BaseModel):
    project_id: int
    total_tasks: int
    pending: int
    in_progress: int
    completed: int
    low_priority: int
    medium_priority: int
    high_priority: int