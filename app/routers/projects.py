from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import (
    get_current_user,
    get_membership,
    get_project_or_404,
    require_member,
    require_owner,
)
from app.models import Project, ProjectMember, User
from app.schemas import (
    AddMember,
    MemberOut,
    Page,
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = Project(
        name=payload.name, description=payload.description, owner_id=user.id
    )
    db.add(project)
    db.flush()
    db.add(ProjectMember(project_id=project.id, user_id=user.id, role="owner"))
    db.commit()
    db.refresh(project)
    return project


@router.get("", response_model=Page)
def list_projects(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """List every project the current user belongs to, newest first."""
    query = (
        db.query(Project)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .filter(ProjectMember.user_id == user.id)
        .order_by(Project.created_at.desc())
    )
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return Page(
        items=[ProjectOut.model_validate(p).model_dump() for p in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = get_project_or_404(db, project_id)
    require_member(db, project_id, user)
    return project


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = get_project_or_404(db, project_id)
    require_owner(db, project_id, user)
    if payload.name is not None:
        project.name = payload.name
    if payload.description is not None:
        project.description = payload.description
    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=204)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = get_project_or_404(db, project_id)
    require_owner(db, project_id, user)
    db.delete(project)
    db.commit()


@router.get("/{project_id}/members", response_model=list[MemberOut])
def list_members(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_or_404(db, project_id)
    require_member(db, project_id, user)
    members = (
        db.query(ProjectMember).filter(ProjectMember.project_id == project_id).all()
    )
    return [
        MemberOut(
            user_id=m.user_id, email=m.user.email, name=m.user.name, role=m.role
        )
        for m in members
    ]


@router.post("/{project_id}/members", response_model=list[MemberOut])
def add_member(
    project_id: int,
    payload: AddMember,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_or_404(db, project_id)
    require_owner(db, project_id, user)
    new_user = db.query(User).filter(User.email == payload.email).first()
    if new_user is None:
        raise HTTPException(status_code=404, detail="No user with that email")
    if get_membership(db, project_id, new_user.id):
        raise HTTPException(status_code=409, detail="User is already a member")
    db.add(ProjectMember(project_id=project_id, user_id=new_user.id, role="member"))
    db.commit()
    return list_members(project_id, db=db, user=user)


@router.delete("/{project_id}/members/{user_id}", status_code=204)
def remove_member(
    project_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_or_404(db, project_id)
    require_owner(db, project_id, user)
    membership = get_membership(db, project_id, user_id)
    if membership is None:
        raise HTTPException(status_code=404, detail="Membership not found")
    if membership.role == "owner":
        raise HTTPException(status_code=400, detail="Cannot remove the project owner")
    db.delete(membership)
    db.commit()
