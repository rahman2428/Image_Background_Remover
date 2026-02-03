from fastapi import FastAPI, UploadFile, File, Form, Response
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.concurrency import run_in_threadpool
from rembg import remove, new_session
import uvicorn

app = FastAPI()

# --- 1. LOAD ALL 3 MODELS ---
# हम तीनों मॉडल्स को तैयार रखेंगे ताकि यूजर स्विच कर सके
sessions = {
    "birefnet-general": new_session("birefnet-general"), # Best for Hair/Pro
    "u2net": new_session("u2net"),                       # Best for Solid Objects
    "isnet-general-use": new_session("isnet-general-use") # Best for Spokes/Edges
}

# ---------------- FRONTEND ----------------
@app.get("/", response_class=HTMLResponse)
def home():
    # Make sure index.html is in the same folder
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

# ---------------- BACKEND ----------------
@app.post("/remove-bg")
async def remove_bg(
    file: UploadFile = File(...), 
    model_type: str = Form("birefnet-general") # Default: BiRefNet
):
    image_bytes = await file.read()

    # 1. SELECT MODEL
    session = sessions.get(model_type, sessions["birefnet-general"])

    # 2. PROCESS IMAGE
    try:
        # NOTE: BiRefNet और ISNet के लिए 'alpha_matting=False' ही बेहतर है 
        # क्योंकि वे खुद Transparency calculate करते हैं।
        # 'alpha_matting=True' बालों को खराब कर सकता है।
        
        output_bytes = await run_in_threadpool(
            remove,
            image_bytes,
            session=session,
            alpha_matting=False 
        )
        return Response(content=output_bytes, media_type="image/png")
        
    except Exception as e:
        print(f"Error: {e}") 
        return JSONResponse(status_code=500, content={"detail": str(e)})

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)