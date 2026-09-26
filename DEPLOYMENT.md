# Deployment Guide

## Local stack

Requires Docker with the Compose plugin.

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Open http://localhost:8000. The local stack includes FastAPI, Redis/RQ, and MinIO for S3-compatible object storage. Set `OPENAI_API_KEY` in `.env` to enable AI generation and expansion; background removal works independently.

### Run without Docker

For local development without Redis or MinIO, run the app in bounded in-process mode:

```powershell
$env:LOCAL_DEV_MODE = "true"
.\.venv-run\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

This mode keeps job status in memory, writes results to the system temp directory, and runs one background worker. It is not durable or horizontally scalable; use the Compose or production Redis/S3 configuration for deployment.

To add local inference capacity, run `docker compose up --build --scale worker=3`. Each worker handles one image job at a time and needs enough memory for its model and inference runtime. The Compose worker has a 6 GiB memory limit as a starting point, not a capacity guarantee.

## Architecture

- The web tier validates uploads (20 MiB default), stores the input in object storage, and enqueues a Redis job. It returns a job ID without waiting for inference.
- The browser polls job status and downloads the completed PNG through the API.
- RQ workers load rembg models and process jobs independently of web request workers.
- Feedback images are stored in object storage rather than instance-local disk.
- The queue rejects new work when its configured backlog limit is reached, returning `503` with `Retry-After`.

## Production deployment

The Compose stack is for local development and integration, not a complete 100,000-user production deployment. Use stateless web replicas behind a managed load balancer and CDN, and scale worker replicas using queue depth and processing latency. Use managed Redis with persistence and high availability, plus S3-compatible object storage with lifecycle rules for job inputs and outputs and an explicit retention policy for feedback.

Configure production with `REDIS_URL`, `S3_BUCKET`, `AWS_REGION`, and the platform's AWS credentials. Set `S3_ENDPOINT_URL` only for non-AWS S3-compatible storage. Keep credentials in a secret manager. Cache or pre-provision model files for worker instances to avoid repeated large downloads during scale-out.

Before public launch, add authentication and per-user/IP rate limits, configure an ingress upload-size limit, set usage quotas for OpenAI-backed features, and monitor queue depth, worker memory, failures, and storage costs. Run a load test against the intended traffic shape. Capacity depends on peak request rate and how many visitors submit images; 100,000 visits over a month is very different from 100,000 concurrent users.

The Compose web service publishes a single local port and is not intended to be scaled directly. In production, let the platform load balancer route to multiple web replicas. Background removal model downloads are cached per worker instance; plan model storage and startup time when autoscaling.

If any previously committed API key was real, revoke it and issue a replacement. Configure the replacement outside source control.