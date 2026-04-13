import uuid
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, field
from typing import Any


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETE = "complete"
    FAILED = "failed"


@dataclass
class Job:
    id: str
    status: JobStatus
    created_at: datetime
    result: Any = None
    error: str | None = None
    progress: dict = field(default_factory=dict)


class JobQueue:
    _jobs: dict[str, Job] = {}

    @classmethod
    def create(cls) -> str:
        job_id = str(uuid.uuid4())
        cls._jobs[job_id] = Job(
            id=job_id,
            status=JobStatus.PENDING,
            created_at=datetime.utcnow(),
        )
        return job_id

    @classmethod
    def update(
        cls,
        job_id: str,
        status: JobStatus,
        result: Any = None,
        error: str | None = None,
        progress: dict | None = None,
    ) -> None:
        if job_id in cls._jobs:
            job = cls._jobs[job_id]
            job.status = status
            if result is not None:
                job.result = result
            if error is not None:
                job.error = error
            if progress is not None:
                job.progress = progress

    @classmethod
    def get(cls, job_id: str) -> Job | None:
        return cls._jobs.get(job_id)
