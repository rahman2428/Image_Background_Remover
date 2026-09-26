import unittest
from unittest.mock import patch
from pathlib import Path

import yaml

from fastapi.testclient import TestClient

import app
import background_jobs


class FakeQueue:
    def __init__(self, count=0):
        self.count = count
        self.enqueued = None

    def enqueue(self, *args, **kwargs):
        self.enqueued = (args, kwargs)


class ScalableJobTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app.app)

    def test_upload_is_stored_and_enqueued(self):
        queue = FakeQueue()
        with (
            patch.object(app, "LOCAL_DEV_MODE", False),
            patch.object(app, "job_queue", queue),
            patch.object(app, "upload_fileobj") as upload,
        ):
            response = self.client.post(
                "/remove-bg",
                files={"file": ("source.png", b"image-bytes", "image/png")},
                data={"model_type": "u2net"},
            )

        self.assertEqual(response.status_code, 202)
        payload = response.json()
        self.assertEqual(payload["status"], "queued")
        self.assertIn(payload["job_id"], payload["status_url"])
        upload.assert_called_once()
        self.assertIsNotNone(queue.enqueued)
        self.assertEqual(queue.enqueued[0][3], "u2net")

    def test_full_queue_returns_retryable_response(self):
        queue = FakeQueue(count=app.MAX_QUEUED_JOBS)
        with (
            patch.object(app, "LOCAL_DEV_MODE", False),
            patch.object(app, "job_queue", queue),
            patch.object(app, "upload_fileobj") as upload,
        ):
            response = self.client.post(
                "/remove-bg",
                files={"file": ("source.png", b"image-bytes", "image/png")},
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.headers["Retry-After"], "30")
        upload.assert_not_called()

    def test_status_endpoint_reports_result_url(self):
        class FinishedJob:
            def get_status(self, refresh=False):
                return "finished"

        with (
            patch.object(app, "LOCAL_DEV_MODE", False),
            patch.object(app, "fetch_job", return_value=FinishedJob()),
        ):
            response = self.client.get("/jobs/example-job")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "finished")
        self.assertEqual(response.json()["result_url"], "/jobs/example-job/result")

    def test_local_mode_is_ready_and_accepts_jobs_without_external_services(self):
        executor = unittest.mock.Mock()
        with app.local_jobs_lock:
            app.local_jobs.clear()
        with (
            patch.object(app, "LOCAL_DEV_MODE", True),
            patch.object(app, "local_executor", executor),
        ):
            ready = self.client.get("/health/ready")
            response = self.client.post(
                "/remove-bg",
                files={"file": ("source.png", b"image-bytes", "image/png")},
            )
            status = self.client.get(response.json()["status_url"])

        self.assertEqual(ready.status_code, 200)
        self.assertEqual(ready.json()["mode"], "local-development")
        self.assertEqual(response.status_code, 202)
        self.assertEqual(status.json()["status"], "queued")
        executor.submit.assert_called_once()

    def test_ai_routes_report_missing_credentials(self):
        if app.client is not None:
            self.skipTest("OpenAI credentials are configured in this environment")

        generated = self.client.post("/generate-ai-bg", json={"prompt": "test"})
        expanded = self.client.post(
            "/expand-photo",
            files={"file": ("source.png", b"unused", "image/png")},
        )

        self.assertEqual(generated.status_code, 503)
        self.assertEqual(expanded.status_code, 503)

    def test_compose_defines_separate_web_and_worker_services(self):
        compose_file = Path(__file__).with_name("docker-compose.yml")
        with compose_file.open(encoding="utf-8") as file:
            compose = yaml.safe_load(file)

        self.assertTrue({"web", "worker", "redis", "minio"}.issubset(compose["services"]))
        self.assertIn("healthcheck", compose["services"]["web"])

    def test_worker_stores_output_and_deletes_input(self):
        with (
            patch.object(background_jobs.storage, "download_bytes", return_value=b"source"),
            patch.object(background_jobs, "get_session", return_value=object()),
            patch.object(background_jobs, "remove", return_value=b"png-result"),
            patch.object(background_jobs.storage, "upload_bytes") as upload,
            patch.object(background_jobs.storage, "delete_object") as delete,
        ):
            result = background_jobs.process_remove_bg("inputs/job", "outputs/job.png", "u2net")

        self.assertEqual(result, "outputs/job.png")
        upload.assert_called_once_with(b"png-result", "outputs/job.png", "image/png")
        delete.assert_called_once_with("inputs/job")


if __name__ == "__main__":
    unittest.main()