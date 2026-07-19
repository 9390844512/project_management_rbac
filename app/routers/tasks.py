from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import (
    Project,
    Task,
    TaskPriority,
    TaskStatus,
    User,
    UserRole,
)
from app.permissions import (
    ensure_can_manage_project,
    ensure_can_view_project,
    is_project_member,
)
from app.schemas import (
    ProjectAnalytics,
    TaskCreate,
    TaskOut,
    TaskStatusUpdate,
    TaskUpdate,
)

router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"],
)


def validate_assignee(
    db: Session,
    project_id: int,
    user_id: int,
) -> User:

    user = db.get(
        User,
        user_id,
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="Assigned user not found",
        )

    if not is_project_member(
        db,
        project_id,
        user_id,
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                "Assigned user must be "
                "a project member"
            ),
        )

    return user


@router.post(
    "",
    response_model=TaskOut,
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    data: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    project = db.get(
        Project,
        data.project_id,
    )

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )

    ensure_can_manage_project(
        project,
        current_user,
    )

    validate_assignee(
        db,
        project.id,
        data.assigned_to,
    )

    task = Task(
        **data.model_dump(),
        created_by=current_user.id,
    )

    db.add(task)
    db.commit()
    db.refresh(task)

    return task


@router.get(
    "",
    response_model=list[TaskOut],
)
def get_tasks(
    project_id: int | None = None,

    task_status: TaskStatus | None = Query(
        default=None,
        alias="status",
    ),

    priority: TaskPriority | None = None,

    skip: int = Query(
        default=0,
        ge=0,
    ),

    limit: int = Query(
        default=20,
        ge=1,
        le=100,
    ),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        get_current_user
    ),
):
    query = select(Task)

    if current_user.role == UserRole.MEMBER:
        query = query.where(
            Task.assigned_to
            == current_user.id
        )

    elif current_user.role == UserRole.MANAGER:
        manager_projects = select(
            Project.id
        ).where(
            Project.created_by
            == current_user.id
        )

        query = query.where(
            Task.project_id.in_(
                manager_projects
            )
        )

    if project_id is not None:
        query = query.where(
            Task.project_id == project_id
        )

    if task_status is not None:
        query = query.where(
            Task.status == task_status
        )

    if priority is not None:
        query = query.where(
            Task.priority == priority
        )

    query = (
        query
        .order_by(Task.created_at.desc())
        .offset(skip)
        .limit(limit)
    )

    tasks = db.scalars(query).all()

    return list(tasks)


@router.get(
    "/{task_id}",
    response_model=TaskOut,
)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    task = db.get(
        Task,
        task_id,
    )

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    project = db.get(
        Project,
        task.project_id,
    )

    ensure_can_view_project(
        db,
        project,
        current_user,
    )

    if (
        current_user.role
        == UserRole.MEMBER
        and task.assigned_to
        != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="You can only view your own tasks",
        )

    return task


@router.put(
    "/{task_id}",
    response_model=TaskOut,
)
def update_task(
    task_id: int,
    data: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    task = db.get(
        Task,
        task_id,
    )

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    project = db.get(
        Project,
        task.project_id,
    )

    if current_user.role == UserRole.MEMBER:

        if task.assigned_to != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You can only update your own task",
            )

        supplied_fields = set(
            data.model_fields_set
        )

        if supplied_fields - {"status"}:
            raise HTTPException(
                status_code=403,
                detail=(
                    "Members can update "
                    "only task status"
                ),
            )

    else:
        ensure_can_manage_project(
            project,
            current_user,
        )

    update_data = data.model_dump(
        exclude_unset=True
    )

    if "assigned_to" in update_data:
        validate_assignee(
            db,
            task.project_id,
            update_data["assigned_to"],
        )

    for field, value in update_data.items():
        setattr(
            task,
            field,
            value,
        )

    db.commit()
    db.refresh(task)

    return task


@router.patch(
    "/{task_id}/status",
    response_model=TaskOut,
)
def update_task_status(
    task_id: int,
    data: TaskStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    task = db.get(
        Task,
        task_id,
    )

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    project = db.get(
        Project,
        task.project_id,
    )

    if current_user.role == UserRole.MEMBER:

        if task.assigned_to != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You can only update your own task",
            )

    else:
        ensure_can_manage_project(
            project,
            current_user,
        )

    task.status = data.status

    db.commit()
    db.refresh(task)

    return task


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    task = db.get(
        Task,
        task_id,
    )

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    project = db.get(
        Project,
        task.project_id,
    )

    ensure_can_manage_project(
        project,
        current_user,
    )

    db.delete(task)
    db.commit()


@router.get(
    "/project/{project_id}/analytics",
    response_model=ProjectAnalytics,
)
def project_analytics(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    project = db.get(
        Project,
        project_id,
    )

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )

    ensure_can_manage_project(
        project,
        current_user,
    )

    tasks = db.scalars(
        select(Task).where(
            Task.project_id == project_id
        )
    ).all()

    result = ProjectAnalytics(
        project_id=project_id,
        total_tasks=len(tasks),
        pending=0,
        in_progress=0,
        completed=0,
        low_priority=0,
        medium_priority=0,
        high_priority=0,
    )

    for task in tasks:

        if task.status == TaskStatus.PENDING:
            result.pending += 1

        elif task.status == TaskStatus.IN_PROGRESS:
            result.in_progress += 1

        elif task.status == TaskStatus.COMPLETED:
            result.completed += 1

        if task.priority == TaskPriority.LOW:
            result.low_priority += 1

        elif task.priority == TaskPriority.MEDIUM:
            result.medium_priority += 1

        elif task.priority == TaskPriority.HIGH:
            result.high_priority += 1

    return result