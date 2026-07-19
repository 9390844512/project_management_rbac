from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Project,
    ProjectMember,
    User,
    UserRole,
)


def is_project_member(
    db: Session,
    project_id: int,
    user_id: int,
) -> bool:

    membership = db.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
    )

    return membership is not None


def can_view_project(
    db: Session,
    project: Project,
    user: User,
) -> bool:

    if user.role == UserRole.ADMIN:
        return True

    if project.created_by == user.id:
        return True

    return is_project_member(
        db,
        project.id,
        user.id,
    )


def can_manage_project(
    project: Project,
    user: User,
) -> bool:

    if user.role == UserRole.ADMIN:
        return True

    return (
        user.role == UserRole.MANAGER
        and project.created_by == user.id
    )


def ensure_can_view_project(
    db: Session,
    project: Project,
    user: User,
) -> None:

    if not can_view_project(
        db,
        project,
        user,
    ):
        raise HTTPException(
            status_code=403,
            detail="You cannot access this project",
        )


def ensure_can_manage_project(
    project: Project,
    user: User,
) -> None:

    if not can_manage_project(
        project,
        user,
    ):
        raise HTTPException(
            status_code=403,
            detail=(
                "Only Admin or the Manager who created "
                "this project can manage it"
            ),
        )