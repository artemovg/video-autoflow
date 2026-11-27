import json
import shutil
import uuid
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from celery.result import AsyncResult

from app.core.config import settings
from app.core.models import JobResponse, ProcessingOptions
from app.providers.registry import list_available_providers
from app.workers.celery_app import celery_app, process_video_task

router = APIRouter(prefix="/api/v1", tags=["video"])


@router.get("/providers")
def get_providers():
    """Возвращает список доступных локальных и облачных нейросетей."""
    return list_available_providers()


@router.post("/jobs", response_model=JobResponse)
async def create_job(
    file: UploadFile = File(...),
    options_json: str = Form(...),
):
    """Загружает сырой видеофайл и ставит задачу обработки в очередь."""
    try:
        options = ProcessingOptions(**json.loads(options_json))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Некорректные параметры: {exc}")

    job_id = str(uuid.uuid4())
    ext = (file.filename or "video.mp4").split(".")[-1]
    saved_path = settings.uploads_dir / f"{job_id}.{ext}"

    with open(saved_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    task = process_video_task.apply_async(
        args=[job_id, str(saved_path), options.model_dump()],
        task_id=job_id,
    )
    return JobResponse(
        job_id=task.id,
        status="QUEUED",
        progress=0,
        message="Задача поставлена в очередь",
    )


@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job_status(job_id: str):
    res = AsyncResult(job_id, app=celery_app)
    if res.state == "PENDING":
        return JobResponse(job_id=job_id, status="PENDING", progress=0, message="Ожидание воркера...")
    if res.state == "PROGRESS":
        meta = res.info or {}
        return JobResponse(
            job_id=job_id,
            status="PROCESSING",
            progress=meta.get("progress", 0),
            message=meta.get("message", "Обработка..."),
        )
    if res.state == "SUCCESS":
        data = res.result or {}
        return JobResponse(
            job_id=job_id,
            status="COMPLETED",
            progress=100,
            message=data.get("message", "Готово"),
            artifacts=data.get("artifacts", []),
        )
    return JobResponse(
        job_id=job_id,
        status="FAILED",
        progress=0,
        message=str(res.info),
    )


@router.get("/jobs/{job_id}/download/{filename}")
def download_artifact(job_id: str, filename: str):
    file_path = settings.outputs_dir / job_id / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Файл не найден")
    return FileResponse(path=file_path, filename=filename)
