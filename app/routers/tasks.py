from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import (
    get_current_user,
    get_membership,
    get_project_or_404,
    require_member,
)
from app.models import Task, TaskPriority, TaskStatus, User
from app.schemas import Page, TaskCreate, TaskOut, TaskUpdate

router = APIRouter(prefix="/projects/{project_id}/tasks", tags=["tasks"])


def _get_task_or_404(db: Session, project_id: int, task_id: int) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.project_id != project_id:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post("", response_model=TaskOut, status_code=201)
def create_task(
    project_id: int,
    payload: TaskCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_or_404(db, project_id)
    require_member(db, project_id, user)
    if payload.assignee_id is not None and get_membership(
        db, project_id, payload.assignee_id
    ) is None:
        raise HTTPException(
            status_code=400, detail="Assignee must be a project member"
        )
    try:
        priority = TaskPriority(payload.priority)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid priority")
    task = Task(
        project_id=project_id,
        title=payload.title,
        description=payload.description,
        priority=priority,
        assignee_id=payload.assignee_id,
        created_by_id=user.id,
        due_date=payload.due_date,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("", response_model=Page)
def list_tasks(
    project_id: int,
    status: str | None = None,
    priority: str | None = None,
    assignee_id: int | None = None,
    q: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """List tasks with filtering, full-text title search and pagination."""
    get_project_or_404(db, project_id)
    require_member(db, project_id, user)
    query = db.query(Task).filter(Task.project_id == project_id)
    if status:
        try:
            query = query.filter(Task.status == TaskStatus(status))
        except ValueError:
            raise HTTPException(status_code=422, detail="Invalid status filter")
    if priority:
        try:
            query = query.filter(Task.priority == TaskPriority(priority))
        except ValueError:
            raise HTTPException(status_code=422, detail="Invalid priority filter")
    if assignee_id is not None:
        query = query.filter(Task.assignee_id == assignee_id)
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Task.title.ilike(like), Task.description.ilike(like)))
    total = query.count()
    items = (
        query.order_by(Task.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return Page(
        items=[TaskOut.model_validate(t).model_dump(mode="json") for t in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{task_id}", response_model=TaskOut)
def get_task(
    project_id: int,
    task_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_or_404(db, project_id)
    require_member(db, project_id, user)
    return _get_task_or_404(db, project_id, task_id)


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    project_id: int,
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_or_404(db, project_id)
    require_member(db, project_id, user)
    task = _get_task_or_404(db, project_id, task_id)
    if payload.title is not None:
        task.title = payload.title
    if payload.description is not None:
        task.description = payload.description
    if payload.status is not None:
        try:
            task.status = TaskStatus(payload.status)
        except ValueError:
            raise HTTPException(status_code=422, detail="Invalid status")
    if payload.priority is not None:
        try:
            task.priority = TaskPriority(payload.priority)
        except ValueError:
            raise HTTPException(status_code=422, detail="Invalid priority")
    if payload.assignee_id is not None:
        if get_membership(db, project_id, payload.assignee_id) is None:
            raise HTTPException(
                status_code=400, detail="Assignee must be a project member"
            )
        task.assignee_id = payload.assignee_id
    if payload.due_date is not None:
        task.due_date = payload.due_date
    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=204)
def delete_task(
    project_id: int,
    task_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_or_404(db, project_id)
    require_member(db, project_id, user)
    task = _get_task_or_404(db, project_id, task_id)
    db.delete(task)
    db.commit()
