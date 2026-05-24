from fastapi import APIRouter, Depends, HTTPException

from app import storage as store
from app.dependencies import require_admin
from app.schemas import AdminStats, UserOut

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats", response_model=AdminStats)
def get_stats(_: UserOut = Depends(require_admin)):
    all_tasks = list(store.tasks.values())
    by_status = {"todo": 0, "in_progress": 0, "done": 0}
    for task in all_tasks:
        s = task["status"]
        if s in by_status:
            by_status[s] += 1
    return AdminStats(total_tasks=len(all_tasks), by_status=by_status)


@router.delete("/tasks/{task_id}", status_code=204)
def admin_delete_task(task_id: int, _: UserOut = Depends(require_admin)):
    if task_id not in store.tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    del store.tasks[task_id]
