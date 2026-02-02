from fastapi import FastAPI, UploadFile, File, Form, Response
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.concurrency import run_in_threadpool
from rembg import remove, new_session
from PIL import Image
import io
import uvicorn

app = FastAPI()

# --- 1. MODEL LOADING ---
# हम ONNX Runtime को CPU पर Fast चलाने के लिए Session Options सेट कर सकते हैं
sessions = {
    "birefnet-general": new_session("birefnet-general"), 
    "u2net": new_session("u2net"),                       
    "isnet-general-use": new_session("isnet-general-use") 
}

# ---------------- FRONTEND ----------------
@app.get("/", response_class=HTMLResponse)
def home():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

# ---------------- BACKEND ----------------
@app.post("/remove-bg")
async def remove_bg(
    file: UploadFile = File(...), 
    model_type: str = Form("birefnet-general")
):
    # 1. READ IMAGE AS PIL
    # बाइट्स को सीधे पढ़ने के बजाय PIL इमेज बनाते हैं ताकि साइज़ कण्ट्रोल कर सकें
    image_bytes = await file.read()
    img = Image.open(io.BytesIO(image_bytes))

    # --- 🚀 SPEED OPTIMIZATION: SMART RESIZING ---
    # अगर इमेज बहुत बड़ी (जैसे 2000px से ज्यादा) है, तो उसे थोड़ा छोटा करें।
    # इससे क्वालिटी सेम रहती है लेकिन स्पीड 3x-4x बढ़ जाती है।
    max_size = 1500  # 1500px काफी HD होता है
    
    if img.width > max_size or img.height > max_size:
        img.thumbnail((max_size, max_size))

    # 2. SELECT MODEL
    session = sessions.get(model_type, sessions["birefnet-general"])

    # 3. PROCESS
    try:
        # हम PIL इमेज को सीधे remove फंक्शन में भेज सकते हैं
        output_img = await run_in_threadpool(
            remove,
            img,  # Resized PIL image भेज रहे हैं
            session=session,
            alpha_matting=False
        )

        # 4. CONVERT BACK TO BYTES
        buf = io.BytesIO()
        output_img.save(buf, format="PNG")
        return Response(content=buf.getvalue(), media_type="image/png")
        
    except Exception as e:
        print(f"Error: {e}") 
        return JSONResponse(status_code=500, content={"detail": str(e)})

if __name__ == "__main__":
    # वर्कर्स को 1 रखें अगर आप लोकल कंप्यूटर पर हैं। सर्वर पर आप इसे बढ़ा सकते हैं।
    uvicorn.run(app, host="0.0.0.0", port=8000)