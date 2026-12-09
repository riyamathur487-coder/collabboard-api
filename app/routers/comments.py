from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, get_project_or_404, require_member
from app.models import Comment, Task, User
from app.schemas import CommentCreate, CommentOut

router = APIRouter(prefix="/projects/{project_id}/tasks/{task_id}/comments", tags=["comments"])


@router.post("", response_model=CommentOut, status_code=201)
def add_comment(
    project_id: int,
    task_id: int,
    payload: CommentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_or_404(db, project_id)
    require_member(db, project_id, user)
    task = db.get(Task, task_id)
    if task is None or task.project_id != project_id:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Task not found")
    comment = Comment(task_id=task_id, author_id=user.id, body=payload.body)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.get("", response_model=list[CommentOut])
def list_comments(
    project_id: int,
    task_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_project_or_404(db, project_id)
    require_member(db, project_id, user)
    return (
        db.query(Comment)
        .filter(Comment.task_id == task_id)
        .order_by(Comment.created_at.asc())
        .all()
    )
