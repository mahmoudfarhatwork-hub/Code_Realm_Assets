import pytest
from factory.jobs import Job, JobQueue, JobStatus


def _job(job_id="job-001"):
    return Job(job_id, "inspect", "manifests/demo/r0001.json")


def test_job_can_pause_and_resume():
    job = _job()
    job.transition(JobStatus.RUNNING)
    job.transition(JobStatus.PAUSED, checkpoint="checkpoints/job-001/step-2.json")
    job.transition(JobStatus.QUEUED)
    job.transition(JobStatus.RUNNING)
    assert job.attempt == 2
    assert job.checkpoint.endswith("step-2.json")


def test_invalid_transition_is_rejected():
    with pytest.raises(ValueError):
        _job().transition(JobStatus.COMPLETED)


def test_retry_ceiling_is_enforced():
    job = Job("job-002", "inspect", "manifest.json", max_attempts=1)
    job.transition(JobStatus.RUNNING)
    job.transition(JobStatus.FAILED, error="worker lost")
    with pytest.raises(ValueError, match="retry ceiling"):
        job.transition(JobStatus.QUEUED)


def test_queue_persists_and_lists_jobs(tmp_path):
    queue = JobQueue(tmp_path / "jobs")
    queue.enqueue(_job())
    loaded = queue.get("job-001")
    assert loaded.status == JobStatus.QUEUED
    loaded.transition(JobStatus.RUNNING)
    queue.update(loaded)
    assert queue.list_jobs()[0].attempt == 1


def test_queue_rejects_duplicate_job_id(tmp_path):
    queue = JobQueue(tmp_path / "jobs")
    queue.enqueue(_job())
    with pytest.raises(FileExistsError):
        queue.enqueue(_job())


def test_invalid_transition_arguments_do_not_mutate_job():
    job = _job()
    with pytest.raises(ValueError, match="job error"):
        job.transition(JobStatus.RUNNING, error=123)
    assert job.status == JobStatus.QUEUED
    assert job.attempt == 0
