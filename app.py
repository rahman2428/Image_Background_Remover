import os
import io
import tempfile
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
import uuid
import base64
import uvicorn
from dotenv import load_dotenv

from fastapi import FastAPI, UploadFile, File, Form, Response, Request, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from starlette.background import BackgroundTask
from fastapi.concurrency import run_in_threadpool
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from botocore.exceptions import BotoCoreError
from openai import AuthenticationError, AsyncOpenAI
from redis import Redis
from redis.exceptions import RedisError
from rq import Queue
from rq.exceptions import NoSuchJobError
from rq.job import Job

from storage import (
    BUCKET_NAME,
    delete_object,
    get_object,
    get_s3_client,
    upload_fileobj,
)
from background_jobs import process_remove_bg, remove_background

# ---------------- LOAD ENV ----------------
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = AsyncOpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
LOCAL_DEV_MODE = os.getenv(
    "LOCAL_DEV_MODE",
    "true" if "REDIS_URL" not in os.environ else "false",
).lower() in {"1", "true", "yes"}
QUEUE_NAME = os.getenv("IMAGE_QUEUE_NAME", "image-processing")
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(20 * 1024 * 1024)))
MAX_QUEUED_JOBS = int(os.getenv("MAX_QUEUED_JOBS", "5000"))
JOB_RETENTION_SECONDS = int(os.getenv("JOB_RETENTION_SECONDS", "86400"))
LOCAL_MAX_PENDING_JOBS = int(os.getenv("LOCAL_MAX_PENDING_JOBS", "4"))
LOCAL_JOB_DIR = os.path.join(tempfile.gettempdir(), "bg-remover-local-jobs")
local_executor = ThreadPoolExecutor(max_workers=1)
local_jobs = {}
local_jobs_lock = Lock()
redis_connection = Redis.from_url(REDIS_URL, socket_connect_timeout=2, socket_timeout=2)
job_queue = Queue(QUEUE_NAME, connection=redis_connection, default_timeout=1200)

app = FastAPI()

# ---------------- STATIC ----------------
app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

# =========================================================
# FRONTEND ROUTES
# =========================================================

@app.get("/health/live")
async def liveness():
    return {"status": "ok"}


@app.get("/health/ready")
async def readiness():
    if LOCAL_DEV_MODE:
        try:
            os.makedirs(LOCAL_JOB_DIR, exist_ok=True)
        except OSError as exc:
            raise HTTPException(status_code=503, detail="Local job storage is unavailable") from exc
        return {"status": "ready", "mode": "local-development"}

    try:
        await run_in_threadpool(redis_connection.ping)
        await run_in_threadpool(get_s3_client().head_bucket, Bucket=BUCKET_NAME)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Service dependencies are unavailable") from exc
    return {"status": "ready"}

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(request, "index.html")

@app.get("/about", response_class=HTMLResponse)
async def about(request: Request):
    return templates.TemplateResponse(request, "about.html")

@app.get("/privacy", response_class=HTMLResponse)
async def privacy(request: Request):
    return templates.TemplateResponse(request, "PrivacyPolicy.html")

@app.get("/help", response_class=HTMLResponse)
async def help(request: Request):
    return templates.TemplateResponse(request, "HelpCenter.html")

@app.get("/faq", response_class=HTMLResponse)
async def faq(request: Request):
    return templates.TemplateResponse(request, "FAQs.html")

@app.get("/contact", response_class=HTMLResponse)
async def contact(request: Request):
    return templates.TemplateResponse(request, "ContactUs.html")

@app.get("/blog", response_class=HTMLResponse)
async def blog(request: Request):
    return templates.TemplateResponse(request, "Blog.html")

@app.get("/terms", response_class=HTMLResponse)
async def terms(request: Request):
    return templates.TemplateResponse(request, "TermsofUse.html")

@app.get("/api-docs", response_class=HTMLResponse)
async def api_docs(request: Request):
    return templates.TemplateResponse(request, "APIDocumentation.html")

@app.get("/cloud-integration", response_class=HTMLResponse)
async def cloud_integration(request: Request):
    return templates.TemplateResponse(request, "CloudIntegration.html")

@app.get("/all-features", response_class=HTMLResponse)
async def all_features(request: Request):
    return templates.TemplateResponse(request, "AllFeatures.html")

@app.get("/developer-resources", response_class=HTMLResponse)
async def developer_resources(request: Request):
    return templates.TemplateResponse(request, "Developers.html")

@app.get("/how-to-use", response_class=HTMLResponse)
async def how_to_use(request: Request):
    return templates.TemplateResponse(request, "HowToUse.html")

@app.get("/photographers", response_class=HTMLResponse)
async def photographers(request: Request):
    return templates.TemplateResponse(request, "Photographers.html")
                                                        
@app.get("/cookies", response_class=HTMLResponse)
async def cookies(request: Request):
    return templates.TemplateResponse(request, "Cookies.html")

# =========================================================
# API: REMOVE BACKGROUND
# =========================================================

@app.post("/remove-bg")
async def remove_bg(
    file: UploadFile = File(...),
    model_type: str = Form("birefnet-general")
):
    if not file.size:
        raise HTTPException(status_code=400, detail="An image file is required")
    if file.size > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds the upload size limit")

    if LOCAL_DEV_MODE:
        with local_jobs_lock:
            pending_count = sum(
                job["status"] in {"queued", "started"}
                for job in local_jobs.values()
            )
            if pending_count >= LOCAL_MAX_PENDING_JOBS:
                raise HTTPException(
                    status_code=503,
                    detail="Local image processor is busy; please retry shortly",
                    headers={"Retry-After": "30"},
                )

            job_id = str(uuid.uuid4())
            local_jobs[job_id] = {"status": "queued"}

        image_bytes = await file.read()
        local_executor.submit(run_local_job, job_id, image_bytes, model_type)
        return JSONResponse(
            status_code=202,
            content={
                "job_id": job_id,
                "status": "queued",
                "status_url": f"/jobs/{job_id}",
                "result_url": f"/jobs/{job_id}/result",
            },
        )

    try:
        queued_count = await run_in_threadpool(lambda: job_queue.count)
        if queued_count >= MAX_QUEUED_JOBS:
            raise HTTPException(
                status_code=503,
                detail="Image processing is busy; please retry shortly",
                headers={"Retry-After": "30"},
            )

        job_id = str(uuid.uuid4())
        input_key = f"inputs/{job_id}"
        output_key = f"outputs/{job_id}.png"
        await run_in_threadpool(upload_fileobj, file.file, input_key, file.content_type)
        await run_in_threadpool(
            job_queue.enqueue,
            process_remove_bg,
            input_key,
            output_key,
            model_type,
            job_id=job_id,
            job_timeout=1200,
            ttl=JOB_RETENTION_SECONDS,
            result_ttl=JOB_RETENTION_SECONDS,
            failure_ttl=JOB_RETENTION_SECONDS,
        )
    except HTTPException:
        raise
    except Exception as exc:
        if "input_key" in locals():
            try:
                await run_in_threadpool(delete_object, input_key)
            except Exception:
                pass
        print("Queue Error:", str(exc))
        raise HTTPException(status_code=503, detail="Image processing is temporarily unavailable") from exc

    return JSONResponse(
        status_code=202,
        content={
            "job_id": job_id,
            "status": "queued",
            "status_url": f"/jobs/{job_id}",
            "result_url": f"/jobs/{job_id}/result",
        },
    )


def run_local_job(job_id, image_bytes, model_type):
    with local_jobs_lock:
        local_jobs[job_id]["status"] = "started"
    try:
        output_bytes = remove_background(image_bytes, model_type)
        os.makedirs(LOCAL_JOB_DIR, exist_ok=True)
        output_path = os.path.join(LOCAL_JOB_DIR, f"{job_id}.png")
        with open(output_path, "wb") as output_file:
            output_file.write(output_bytes)
        with local_jobs_lock:
            local_jobs[job_id].update(status="finished", output_path=output_path)
    except Exception as exc:
        print("Local Remove BG Error:", str(exc))
        with local_jobs_lock:
            local_jobs[job_id].update(status="failed", detail="Image processing failed")


def fetch_job(job_id):
    try:
        return Job.fetch(job_id, connection=redis_connection)
    except NoSuchJobError as exc:
        raise HTTPException(status_code=404, detail="Processing job not found") from exc


@app.get("/jobs/{job_id}")
async def job_status(job_id: str):
    if LOCAL_DEV_MODE:
        with local_jobs_lock:
            job = local_jobs.get(job_id)
            if job is None:
                raise HTTPException(status_code=404, detail="Processing job not found")
            response = {"job_id": job_id, "status": job["status"]}
            if job["status"] == "finished":
                response["result_url"] = f"/jobs/{job_id}/result"
            elif job["status"] == "failed":
                response["detail"] = job["detail"]
            return response

    job = await run_in_threadpool(fetch_job, job_id)
    raw_status = await run_in_threadpool(job.get_status, refresh=True)
    status = getattr(raw_status, "value", raw_status)
    response = {"job_id": job_id, "status": status}
    if status == "finished":
        response["result_url"] = f"/jobs/{job_id}/result"
    elif status == "failed":
        response["detail"] = "Image processing failed"
    return response


@app.get("/jobs/{job_id}/result")
async def job_result(job_id: str):
    if LOCAL_DEV_MODE:
        with local_jobs_lock:
            job = local_jobs.get(job_id)
            if job is None:
                raise HTTPException(status_code=404, detail="Processing job not found")
            if job["status"] != "finished":
                raise HTTPException(status_code=409, detail="Image processing is not complete")
            return FileResponse(job["output_path"], media_type="image/png")

    job = await run_in_threadpool(fetch_job, job_id)
    raw_status = await run_in_threadpool(job.get_status, refresh=True)
    status = getattr(raw_status, "value", raw_status)
    if status != "finished":
        raise HTTPException(status_code=409, detail="Image processing is not complete")

    try:
        result = await run_in_threadpool(get_object, f"outputs/{job_id}.png")
    except BotoCoreError as exc:
        raise HTTPException(status_code=503, detail="Image result is temporarily unavailable") from exc

    body = result["Body"]
    return StreamingResponse(
        body,
        media_type="image/png",
        background=BackgroundTask(body.close),
        headers={"Cache-Control": "private, max-age=3600"},
    )


# =========================================================
# API: GENERATE AI BACKGROUND (OPENAI PROFESSIONAL)
# =========================================================

@app.post("/generate-ai-bg")
async def generate_ai_bg(request: Request):
    try:
        if client is None:
            return JSONResponse(
                status_code=503,
                content={"detail": "AI features require a valid OPENAI_API_KEY environment variable"}
            )

        data = await request.json()
        prompt = data.get("prompt")

        if not prompt:
            return JSONResponse(status_code=400, content={"detail": "Prompt is required"})

        enhanced_prompt = f"""
        {prompt},
        ultra realistic background,
        cinematic lighting,
        high detail,
        professional photography,
        8k resolution
        """

        result = await client.images.generate(
            model="dall-e-3", # Upgraded to dall-e-3 for better quality
            prompt=enhanced_prompt,
            size="1024x1024"
        )

        image_url = result.data[0].url
        # Note: dall-e-3 usually returns URL. If you need base64, 
        # dall-e-2 supports response_format="b64_json".
        return {"image_url": image_url}

    except AuthenticationError:
        return JSONResponse(
            status_code=503,
            content={"detail": "OPENAI_API_KEY is invalid or expired; configure a valid key to use AI features"}
        )
    except Exception as e:
        print("AI Generation Error:", str(e))
        return JSONResponse(
            status_code=500,
            content={"detail": "AI image generation failed"}
        )

# =========================================================
# API: AI PHOTO EXPANSION (OUTPAINTING)
# =========================================================

def prepare_expansion_image(image_bytes, ratio):
    from PIL import Image

    original_img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
    width, height = original_img.size
    target_size = 1024
    scale_factor = (target_size / ratio) / max(width, height)
    scaled_w = int(width * scale_factor)
    scaled_h = int(height * scale_factor)
    scaled_img = original_img.resize((scaled_w, scaled_h), Image.LANCZOS)
    canvas = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
    offset = ((target_size - scaled_w) // 2, (target_size - scaled_h) // 2)
    canvas.paste(scaled_img, offset)
    byte_io = io.BytesIO()
    canvas.save(byte_io, format="PNG")
    return byte_io.getvalue()

@app.post("/expand-photo")
async def expand_photo(
    file: UploadFile = File(...),
    ratio: float = Form(1.5)
):
    try:
        if client is None:
            return JSONResponse(
                status_code=503,
                content={"detail": "AI features require a valid OPENAI_API_KEY environment variable"}
            )

        if file.size and file.size > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Image exceeds the upload size limit")
        if not 0.25 <= ratio <= 4:
            raise HTTPException(status_code=400, detail="Ratio must be between 0.25 and 4")

        image_bytes = await file.read()
        png_data = await run_in_threadpool(prepare_expansion_image, image_bytes, ratio)

        response = await client.images.edit(
            image=png_data,
            mask=png_data,
            prompt="Seamlessly expand the background and environment of this photo, matching colors, lighting, and style perfectly.",
            n=1,
            size="1024x1024",
            response_format="b64_json"
        )

        return {"image_base64": response.data[0].b64_json}

    except AuthenticationError:
        return JSONResponse(
            status_code=503,
            content={"detail": "OPENAI_API_KEY is invalid or expired; configure a valid key to use AI features"}
        )
    except Exception as e:
        print("Expansion Error:", str(e))
        return JSONResponse(status_code=500, content={"detail": f"Expansion failed: {str(e)}"})


# =========================================================
# API: SMART FEEDBACK PIPELINE  
# =========================================================

@app.post("/report-bad-result")
async def report_bad_result(
    original: UploadFile = File(...),
    result: UploadFile = File(...)
):
    if (original.size or 0) > MAX_UPLOAD_BYTES or (result.size or 0) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Feedback image exceeds the upload size limit")

    unique_id = str(uuid.uuid4())
    try:
        await run_in_threadpool(
            upload_fileobj,
            original.file,
            f"feedback/{unique_id}/original",
            original.content_type,
        )
        await run_in_threadpool(
            upload_fileobj,
            result.file,
            f"feedback/{unique_id}/result",
            result.content_type,
        )

        return {"status": "success", "message": "Feedback saved"}

    except Exception as e:
        print("Feedback Error:", str(e))
        raise HTTPException(status_code=503, detail="Feedback storage is temporarily unavailable") from e


# =========================================================

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)