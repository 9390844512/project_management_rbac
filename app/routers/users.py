from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_roles
from app.models import User, UserRole
from app.schemas import (
    UserOut,
    UserRoleUpdate,
)

router = APIRouter(
    prefix="/users",
    tags=["Users"],
)


@router.get(
    "",
    response_model=list[UserOut],
)
def get_all_users(
    db: Session = Depends(get_db),
    current_admin: User = Depends(
        require_roles(UserRole.ADMIN)
    ),
):
    users = db.scalars(
        select(User).order_by(User.id)
    ).all()

    return list(users)


@router.patch(
    "/{user_id}/role",
    response_model=UserOut,
)
def update_user_role(
    user_id: int,
    data: UserRoleUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(
        require_roles(UserRole.ADMIN)
    ),
):
    user = db.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    if (
        user.id == current_admin.id
        and data.role != UserRole.ADMIN
    ):
        raise HTTPException(
            status_code=400,
            detail="You cannot remove your own Admin role",
        )

    user.role = data.role

    db.commit()
    db.refresh(user)

    return user