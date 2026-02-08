from fastapi import FastAPI, UploadFile, File, Form, Response, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.concurrency import run_in_threadpool
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from rembg import remove, new_session
import uvicorn

app = FastAPI()

# --- 1. MOUNT STATIC FILES ---
# यह आपकी CSS, Images और JS फाइलों को लोड करने के लिए जरूरी है
app.mount("/static", StaticFiles(directory="static"), name="static")

# --- 2. LOAD MODELS ---
sessions = {
    "birefnet-general": new_session("birefnet-general"),
    "u2net": new_session("u2net"),
    "isnet-general-use": new_session("isnet-general-use")
}

templates = Jinja2Templates(directory="templates")

# ---------------- FRONTEND ROUTES ----------------

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/about", response_class=HTMLResponse)
async def about(request: Request):
    return templates.TemplateResponse("about.html", {"request": request})

@app.get("/privacy", response_class=HTMLResponse)
async def privacy(request: Request):
    return templates.TemplateResponse("PrivacyPolicy.html", {"request": request})

@app.get("/help", response_class=HTMLResponse)
async def help(request: Request):
    return templates.TemplateResponse("HelpCenter.html", {"request": request})

@app.get("/faq", response_class=HTMLResponse)
async def faq(request: Request):
    return templates.TemplateResponse("FAQs.html", {"request": request})

@app.get("/contact", response_class=HTMLResponse)
async def contact(request: Request):
    return templates.TemplateResponse("ContactUs.html", {"request": request})

@app.get("/blog", response_class=HTMLResponse)
async def blog(request: Request):
    return templates.TemplateResponse("Blog.html", {"request": request})

@app.get("/terms", response_class=HTMLResponse)
async def terms(request: Request):
    return templates.TemplateResponse("TermsofUse.html", {"request": request})

@app.get("/api-docs", response_class=HTMLResponse)
async def api_docs(request: Request):
    return templates.TemplateResponse("APIDocumentation.html", {"request": request})

@app.get("/cloud-integration", response_class=HTMLResponse)
async def cloud_integration(request: Request):
    return templates.TemplateResponse("CloudIntegration.html", {"request": request})

@app.get("/all-features", response_class=HTMLResponse)
async def all_features(request: Request):
    return templates.TemplateResponse("AllFeatures.html", {"request": request})

@app.get("/developer-resources", response_class=HTMLResponse)
async def developer_resources(request: Request):
    return templates.TemplateResponse("Developers.html", {"request": request})

@app.get("/how-to-use", response_class=HTMLResponse)
async def how_to_use(request: Request):
    return templates.TemplateResponse("HowToUse.html", {"request": request})

@app.get("/photographers", response_class=HTMLResponse)
async def photographers(request: Request):
    return templates.TemplateResponse("Photographers.html", {"request": request})

@app.get("/cookies", response_class=HTMLResponse)
async def cookies(request: Request):
    return templates.TemplateResponse("Cookies.html", {"request": request})


 
    






# ---------------- BACKEND PROCESSING ----------------

@app.post("/remove-bg")
async def remove_bg(
    file: UploadFile = File(...), 
    model_type: str = Form("birefnet-general")
):
    image_bytes = await file.read()
    session = sessions.get(model_type, sessions["birefnet-general"])

    try:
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



 # RECAPTCHA_SECRET_KEY = "6LcqC2MsAAAAAJNmFNgOHlGFyxxpn1laQt37SEw1"  # इसे अपने Google reCAPTCHA Secret Key से बदलें

# @app.post("/remove-bg")
# async def remove_bg(
#     request: Request, # Request ऑब्जेक्ट यहाँ ज़रूरी है
#     file: UploadFile = File(...), 
#     model_type: str = Form("birefnet-general")
# ):
#     # 1. HTML फ़ॉर्म से reCAPTCHA टोकन प्राप्त करें
#     form_data = await request.form()
#     recaptcha_response = form_data.get("g-recaptcha-response")

#     if not recaptcha_response:
#         return JSONResponse(status_code=400, content={"detail": "Please complete the CAPTCHA."})

#     # 2. Google API के साथ टोकन को Verify करें
#     verify_url = "https://www.google.com/recaptcha/api/siteverify"
#     payload = {
#         "secret": RECAPTCHA_SECRET_KEY,
#         "response": recaptcha_response
#     }
    
#     response = requests.post(verify_url, data=payload)
#     result = response.json()

#     # 3. अगर वेरिफिकेशन फेल हो जाए
#     if not result.get("success"):
#         return JSONResponse(status_code=400, content={"detail": "Human verification failed. Try again."})

#     # 4. अगर वेरिफिकेशन सफल हो, तो इमेज प्रोसेसिंग शुरू करें
#     image_bytes = await file.read()
#     session = sessions.get(model_type, sessions["birefnet-general"])

#     try:
#         output_bytes = await run_in_threadpool(
#             remove,
#             image_bytes,
#             session=session,
#             alpha_matting=False 
#         )
#         return Response(content=output_bytes, media_type="image/png")
        
#     except Exception as e:
#         print(f"Error: {e}") 
#         return JSONResponse(status_code=500, content={"detail": str(e)})

# if __name__ == "__main__":
#     uvicorn.run(app, host="0.0.0.0", port=8000)