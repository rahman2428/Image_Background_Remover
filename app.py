import os
import io
import uuid
import base64
import uvicorn
from dotenv import load_dotenv

from fastapi import FastAPI, UploadFile, File, Form, Response, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.concurrency import run_in_threadpool
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from rembg import remove, new_session
from openai import AuthenticationError, OpenAI
from PIL import Image

# ---------------- LOAD ENV ----------------
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

app = FastAPI()

# ---------------- STATIC ----------------
app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

# ---------------- LOAD BG REMOVAL MODELS ----------------
MODEL_TYPES = {"birefnet-general", "u2net", "isnet-general-use"}
sessions = {}


def get_session(model_type):
    model_name = model_type if model_type in MODEL_TYPES else "birefnet-general"
    if model_name not in sessions:
        sessions[model_name] = new_session(model_name)
    return sessions[model_name]

# ---------------- FEEDBACK FOLDERS ----------------
DATASET_DIR = "training_dataset"
ORIGINAL_DIR = os.path.join(DATASET_DIR, "original")
RESULTS_DIR = os.path.join(DATASET_DIR, "results")

os.makedirs(ORIGINAL_DIR, exist_ok=True)
os.makedirs(RESULTS_DIR, exist_ok=True)

# =========================================================
# FRONTEND ROUTES
# =========================================================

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
    image_bytes = await file.read()
    try:
        session = await run_in_threadpool(get_session, model_type)
        output_bytes = await run_in_threadpool(
            remove,
            image_bytes,
            session=session,
            alpha_matting=False
        )

        return Response(content=output_bytes, media_type="image/png")

    except Exception as e:
        print("Remove BG Error:", str(e))
        return JSONResponse(status_code=500, content={"detail": "Background removal failed"})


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

        result = client.images.generate(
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

        # 1. Load the original image and convert to RGBA
        image_bytes = await file.read()
        original_img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
        width, height = original_img.size

        # 2. Calculate new dimensions (Target 1024x1024 for OpenAI)
        # We resize the original to fit inside a 1024x1024 canvas with padding
        target_size = 1024
        scale_factor = (target_size / ratio) / max(width, height)
        
        scaled_w = int(width * scale_factor)
        scaled_h = int(height * scale_factor)
        scaled_img = original_img.resize((scaled_w, scaled_h), Image.LANCZOS)

        # 3. Create a transparent canvas and center the scaled image
        canvas = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
        offset = ((target_size - scaled_w) // 2, (target_size - scaled_h) // 2)
        canvas.paste(scaled_img, offset)

        # 4. Save to Bytes for API
        byte_io = io.BytesIO()
        canvas.save(byte_io, format="PNG")
        png_data = byte_io.getvalue()

        # 5. Call OpenAI Edit Endpoint (Outpainting)
        # The transparent pixels in the 'image' act as the area to be filled
        response = client.images.edit(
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
    try:
        unique_id = str(uuid.uuid4())

        original_bytes = await original.read()
        with open(os.path.join(ORIGINAL_DIR, f"{unique_id}_original.jpg"), "wb") as f:
            f.write(original_bytes)

        result_bytes = await result.read()
        with open(os.path.join(RESULTS_DIR, f"{unique_id}_bad_result.png"), "wb") as f:
            f.write(result_bytes)

        return {"status": "success", "message": "Feedback saved"}

    except Exception as e:
        print("Feedback Error:", str(e))
        return JSONResponse(status_code=500, content={"detail": "Failed to save feedback"})


# =========================================================

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)