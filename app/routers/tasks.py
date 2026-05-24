from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from app import storage as store
from app.dependencies import get_current_user
from app.schemas import TaskCreate, TaskOut, TaskStatus, TaskStatusUpdate, UserOut

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("", response_model=TaskOut, status_code=201)
def create_task(task: TaskCreate, user: UserOut = Depends(get_current_user)):
    task_id  = store.next_id()
    task_data = {"id": task_id, **task.model_dump(), "owner_id": user.id}
    store.tasks[task_id] = task_data
    return task_data


@router.get("", response_model=list[TaskOut])
def list_tasks(
    status:       Optional[str] = None,
    min_priority: Optional[int] = None,
    user: UserOut = Depends(get_current_user),
):
    result = [t for t in store.tasks.values() if t["owner_id"] == user.id]
    if status:
        result = [t for t in result if t["status"] == status]
    if min_priority is not None:
        result = [t for t in result if t["priority"] >= min_priority]
    return result


@router.get("/{task_id}", response_model=TaskOut)
def get_task(task_id: int, user: UserOut = Depends(get_current_user)):
    task = store.tasks.get(task_id)
    if not task or task["owner_id"] != user.id:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.patch("/{task_id}/status", response_model=TaskOut)
def update_status(
    task_id: int,
    update:  TaskStatusUpdate,
    user:    UserOut = Depends(get_current_user),
):
    task = store.tasks.get(task_id)
    if not task or task["owner_id"] != user.id:
        raise HTTPException(status_code=404, detail="Task not found")
    store.tasks[task_id]["status"] = update.status
    return store.tasks[task_id]


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, user: UserOut = Depends(get_current_user)):
    task = store.tasks.get(task_id)
    if not task or task["owner_id"] != user.id:
        raise HTTPException(status_code=404, detail="Task not found")
    del store.tasks[task_id]
