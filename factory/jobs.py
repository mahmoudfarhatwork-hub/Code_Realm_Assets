"""Persistable single-coordinator job queue with bounded retries and checkpoints."""
from __future__ import annotations

from dataclasses import dataclass, asdict, replace
from datetime import datetime, timezone
from enum import StrEnum
import json
import os
from pathlib import Path
import re
from typing import Any

from .models import validate_relative_file_path


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


_ALLOWED = {
    JobStatus.QUEUED: {JobStatus.RUNNING, JobStatus.CANCELLED},
    JobStatus.RUNNING: {JobStatus.PAUSED, JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED},
    JobStatus.PAUSED: {JobStatus.QUEUED, JobStatus.CANCELLED},
    JobStatus.FAILED: {JobStatus.QUEUED, JobStatus.CANCELLED},
    JobStatus.COMPLETED: set(),
    JobStatus.CANCELLED: set(),
}
_JOB_ID = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{2,79}$")
_TASK_TYPE = re.compile(r"^[a-z][a-z0-9_-]{1,39}$")


@dataclass(slots=True)
class Job:
    job_id: str
    task_type: str
    input_manifest: str
    status: JobStatus = JobStatus.QUEUED
    checkpoint: str = ""
    attempt: int = 0
    max_attempts: int = 3
    updated_at: str = ""
    last_error: str = ""

    def validate(self) -> None:
        if not isinstance(self.job_id, str) or not _JOB_ID.fullmatch(self.job_id):
            raise ValueError("job_id must be 3-80 letters, digits, dots, underscores or hyphens")
        if not isinstance(self.task_type, str) or not _TASK_TYPE.fullmatch(self.task_type):
            raise ValueError("task_type must be a lowercase slug")
        validate_relative_file_path(self.input_manifest, "input_manifest")
        if not isinstance(self.status, JobStatus):
            raise ValueError("invalid job status")
        if isinstance(self.attempt, bool) or not isinstance(self.attempt, int) or self.attempt < 0:
            raise ValueError("attempt must be a non-negative integer")
        if (isinstance(self.max_attempts, bool) or not isinstance(self.max_attempts, int)
                or not 1 <= self.max_attempts <= 20):
            raise ValueError("max_attempts must be between 1 and 20")
        if self.attempt > self.max_attempts:
            raise ValueError("attempt cannot exceed max_attempts")
        if self.checkpoint:
            validate_relative_file_path(self.checkpoint, "checkpoint")
        if not isinstance(self.updated_at, str) or not isinstance(self.last_error, str):
            raise ValueError("updated_at and last_error must be strings")

    def transition(self, new_status: JobStatus, *, checkpoint: str | None = None, error: str = "") -> None:
        if not isinstance(new_status, JobStatus):
            new_status = JobStatus(new_status)
        if new_status not in _ALLOWED[self.status]:
            raise ValueError(f"invalid job transition: {self.status.value} -> {new_status.value}")
        if not isinstance(error, str):
            raise ValueError("job error must be a string")
        if checkpoint is not None and not isinstance(checkpoint, str):
            raise ValueError("checkpoint must be a string or null")
        if checkpoint:
            validate_relative_file_path(checkpoint, "checkpoint")

        next_attempt = self.attempt
        if new_status == JobStatus.RUNNING:
            if next_attempt >= self.max_attempts:
                raise ValueError("job retry ceiling reached")
            next_attempt += 1
        if new_status == JobStatus.QUEUED and self.status == JobStatus.FAILED and next_attempt >= self.max_attempts:
            raise ValueError("job retry ceiling reached")

        candidate = replace(
            self,
            status=new_status,
            checkpoint=self.checkpoint if checkpoint is None else checkpoint,
            attempt=next_attempt,
            updated_at=datetime.now(timezone.utc).isoformat(),
            last_error=error,
        )
        candidate.validate()
        self.status = candidate.status
        self.checkpoint = candidate.checkpoint
        self.attempt = candidate.attempt
        self.updated_at = candidate.updated_at
        self.last_error = candidate.last_error

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return asdict(self) | {"status": self.status.value}

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "Job":
        allowed = {"job_id", "task_type", "input_manifest", "status", "checkpoint", "attempt",
                   "max_attempts", "updated_at", "last_error"}
        if not isinstance(raw, dict) or set(raw) - allowed:
            raise ValueError("invalid job record or unknown fields")
        try:
            job = cls(**(raw | {"status": JobStatus(raw["status"])}))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"invalid job record: {exc}") from exc
        job.validate()
        return job


class JobStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def save(self, job: Job) -> None:
        data = job.to_dict()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(self.path.suffix + ".tmp")
        with temp.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(data, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, self.path)

    def load(self) -> Job:
        with self.path.open("r", encoding="utf-8") as stream:
            raw = json.load(stream)
        return Job.from_dict(raw)


class JobQueue:
    """File-per-job queue for one coordinator. Not a distributed locking service."""

    def __init__(self, directory: str | Path):
        self.directory = Path(directory)

    def enqueue(self, job: Job) -> Path:
        job.validate()
        path = self.directory / f"{job.job_id}.json"
        if path.exists():
            raise FileExistsError(path)
        JobStore(path).save(job)
        return path

    def get(self, job_id: str) -> Job:
        if not isinstance(job_id, str) or not _JOB_ID.fullmatch(job_id):
            raise ValueError("invalid job_id")
        return JobStore(self.directory / f"{job_id}.json").load()

    def update(self, job: Job) -> None:
        path = self.directory / f"{job.job_id}.json"
        if not path.is_file():
            raise FileNotFoundError(path)
        JobStore(path).save(job)

    def list_jobs(self) -> list[Job]:
        if not self.directory.exists():
            return []
        return [JobStore(path).load() for path in sorted(self.directory.glob("*.json"))]
