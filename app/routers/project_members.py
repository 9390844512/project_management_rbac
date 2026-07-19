from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from sqlalchemy import select
from sqlalchemy.orm import (
    Session,
    selectinload,
)

from app.database import get_db
from app.dependencies import get_current_user
from app.models import (
    Project,
    ProjectMember,
    User,
)
from app.permissions import (
    ensure_can_manage_project,
    ensure_can_view_project,
)
from app.schemas import (
    ProjectMemberCreate,
    ProjectMemberOut,
)

router = APIRouter(
    prefix="/projects",
    tags=["Project Members"],
)


@router.post(
    "/{project_id}/members",
    response_model=ProjectMemberOut,
    status_code=status.HTTP_201_CREATED,
)
def add_project_member(
    project_id: int,
    data: ProjectMemberCreate,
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

    user = db.get(
        User,
        data.user_id,
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    existing_membership = db.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id
            == project_id,

            ProjectMember.user_id
            == data.user_id,
        )
    )

    if existing_membership:
        raise HTTPException(
            status_code=409,
            detail="User is already a project member",
        )

    membership = ProjectMember(
        project_id=project_id,
        user_id=data.user_id,
    )

    db.add(membership)
    db.commit()

    membership = db.scalar(
        select(ProjectMember)
        .options(
            selectinload(
                ProjectMember.user
            )
        )
        .where(
            ProjectMember.id
            == membership.id
        )
    )

    return membership


@router.get(
    "/{project_id}/members",
    response_model=list[ProjectMemberOut],
)
def get_project_members(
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

    members = db.scalars(
        select(ProjectMember)
        .options(
            selectinload(
                ProjectMember.user
            )
        )
        .where(
            ProjectMember.project_id
            == project_id
        )
        .order_by(ProjectMember.id)
    ).all()

    return list(members)


@router.delete(
    "/{project_id}/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_project_member(
    project_id: int,
    user_id: int,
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

    if project.created_by == user_id:
        raise HTTPException(
            status_code=400,
            detail="Project creator cannot be removed",
        )

    membership = db.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id
            == project_id,

            ProjectMember.user_id
            == user_id,
        )
    )

    if not membership:
        raise HTTPException(
            status_code=404,
            detail="Membership not found",
        )

    db.delete(membership)
    db.commit()