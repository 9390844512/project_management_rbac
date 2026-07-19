from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import (
    get_current_user,
    require_roles,
)
from app.models import (
    Project,
    ProjectMember,
    User,
    UserRole,
)
from app.permissions import (
    ensure_can_manage_project,
    ensure_can_view_project,
)
from app.schemas import (
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
)

router = APIRouter(
    prefix="/projects",
    tags=["Projects"],
)


@router.post(
    "",
    response_model=ProjectOut,
    status_code=status.HTTP_201_CREATED,
)
def create_project(
    data: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.MANAGER,
        )
    ),
):
    project = Project(
        name=data.name.strip(),
        description=data.description,
        created_by=current_user.id,
    )

    db.add(project)
    db.flush()

    membership = ProjectMember(
        project_id=project.id,
        user_id=current_user.id,
    )

    db.add(membership)

    db.commit()
    db.refresh(project)

    return project


@router.get(
    "",
    response_model=list[ProjectOut],
)
def get_projects(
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
    if current_user.role == UserRole.ADMIN:
        query = (
            select(Project)
            .order_by(Project.created_at.desc())
            .offset(skip)
            .limit(limit)
        )

    else:
        query = (
            select(Project)
            .outerjoin(ProjectMember)
            .where(
                or_(
                    Project.created_by
                    == current_user.id,

                    ProjectMember.user_id
                    == current_user.id,
                )
            )
            .distinct()
            .order_by(
                Project.created_at.desc()
            )
            .offset(skip)
            .limit(limit)
        )

    projects = db.scalars(query).all()

    return list(projects)


@router.get(
    "/{project_id}",
    response_model=ProjectOut,
)
def get_project(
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

    ensure_can_view_project(
        db,
        project,
        current_user,
    )

    return project


@router.put(
    "/{project_id}",
    response_model=ProjectOut,
)
def update_project(
    project_id: int,
    data: ProjectUpdate,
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

    update_data = data.model_dump(
        exclude_unset=True
    )

    for field, value in update_data.items():
        setattr(
            project,
            field,
            value,
        )

    db.commit()
    db.refresh(project)

    return project


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(UserRole.ADMIN)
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

    db.delete(project)
    db.commit()