from fastapi import FastAPI, UploadFile, File, Response
from fastapi.responses import HTMLResponse
from rembg import remove
import uvicorn

app = FastAPI()

# ---------------- FRONTEND (With new features) ----------------
@app.get("/", response_class=HTMLResponse)
def home():
    return """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>TECHVIMAN Background Remover</title>
<link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
<style>
    :root {
        --primary: #6366f1;
        --secondary: #a855f7;
        --accent: #ec4899;
        --glass: rgba(30, 41, 59, 0.85);
        --border: rgba(255, 255, 255, 0.1);
        --text: #f8fafc;
        --bg-dark: #0f172a;
    }

    * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Segoe UI', sans-serif; }

    body {
        min-height: 100vh;
        background: var(--bg-dark);
        background-image: 
            radial-gradient(at 0% 0%, hsla(253,16%,7%,1) 0, transparent 50%), 
            radial-gradient(at 50% 0%, hsla(225,39%,30%,1) 0, transparent 50%), 
            radial-gradient(at 100% 0%, hsla(339,49%,30%,1) 0, transparent 50%);
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 20px; 
        color: var(--text);
        overflow-x: hidden; 
        overflow-y: auto; 
    }

    .orb { position: absolute; border-radius: 50%; filter: blur(80px); opacity: 0.5; z-index: -1; animation: float 10s infinite alternate; }
    .orb-1 { width: 300px; height: 300px; background: var(--primary); top: -5%; left: -5%; }
    .orb-2 { width: 250px; height: 250px; background: var(--secondary); bottom: -5%; right: -5%; animation-delay: -5s; }
    @keyframes float { from { transform: translateY(0); } to { transform: translateY(-30px); } }

    .card {
        width: 100%;
        max-width: 480px;
        padding: 30px;
        background: var(--glass);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border: 1px solid var(--border);
        border-radius: 24px;
        box-shadow: 0 20px 40px rgba(0,0,0,0.4);
        text-align: center;
        margin: auto;
        position: relative;
    }

    h1 { font-size: 26px; font-weight: 700; margin-bottom: 8px; letter-spacing: -0.5px; }
    .subtitle { color: #94a3b8; font-size: 14px; margin-bottom: 25px; line-height: 1.4; }

    .upload-area {
        border: 2px dashed rgba(255,255,255,0.2);
        border-radius: 16px;
        padding: 30px 20px;
        cursor: pointer;
        transition: 0.3s;
        background: rgba(0,0,0,0.2);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
    }
    .upload-area:hover { border-color: var(--primary); background: rgba(99, 102, 241, 0.1); }
    
    .preview-container {
        margin-top: 20px;
        display: none;
        position: relative;
        border-radius: 16px;
        overflow: hidden;
        /* Checkerboard pattern for transparency */
        background-image: linear-gradient(45deg, #ccc 25%, transparent 25%), linear-gradient(-45deg, #ccc 25%, transparent 25%), linear-gradient(45deg, transparent 75%, #ccc 75%), linear-gradient(-45deg, transparent 75%, #ccc 75%);
        background-size: 20px 20px;
        background-position: 0 0, 0 10px, 10px -10px, -10px 0px;
        border: 1px solid var(--border);
    }
    
    img { 
        width: 100%; 
        height: auto; 
        max-height: 400px; 
        object-fit: contain;
        display: block; 
        background-color: transparent; /* Default */
        transition: background-color 0.3s ease;
    }

    .loader {
        position: absolute; inset: 0;
        background: rgba(0,0,0,0.75);
        backdrop-filter: blur(4px);
        display: none;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        z-index: 10;
    }
    .spinner {
        width: 36px; height: 36px;
        border: 3px solid rgba(255,255,255,0.3);
        border-top-color: var(--primary);
        border-radius: 50%;
        animation: spin 1s infinite linear;
        margin-bottom: 12px;
    }
    @keyframes spin { to { transform: rotate(360deg); } }

    .btn {
        width: 100%;
        margin-top: 20px;
        padding: 14px;
        border: none;
        border-radius: 12px;
        background: linear-gradient(135deg, var(--primary), var(--secondary));
        color: white;
        font-weight: 600;
        font-size: 16px;
        cursor: pointer;
        transition: transform 0.2s, box-shadow 0.2s;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 8px;
    }
    .btn:active { transform: scale(0.98); }
    .btn:disabled { opacity: 0.7; cursor: not-allowed; }
    
    /* New Styles for Controls */
    .controls-container {
        display: none; /* Hidden initially */
        margin-top: 20px;
        flex-direction: column;
        gap: 15px;
        padding-top: 15px;
        border-top: 1px solid var(--border);
    }
    
    .control-row {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 10px;
        flex-wrap: wrap;
    }
    
    .secondary-btn {
        background: rgba(255,255,255,0.1);
        border: 1px solid rgba(255,255,255,0.2);
        padding: 8px 16px;
        font-size: 14px;
        width: auto;
    }
    .secondary-btn:hover { background: rgba(255,255,255,0.2); }
    
    .color-btn {
        width: 30px; height: 30px;
        border-radius: 50%;
        border: 2px solid rgba(255,255,255,0.3);
        cursor: pointer;
        transition: all 0.2s;
    }
    .color-btn:hover { transform: scale(1.1); }
    .color-btn.selected {
        border-color: var(--accent);
        box-shadow: 0 0 0 2px var(--bg-dark), 0 0 0 4px var(--accent);
    }
    .transparent-btn {
        background-image: linear-gradient(45deg, #ccc 25%, transparent 25%), linear-gradient(-45deg, #ccc 25%, transparent 25%), linear-gradient(45deg, transparent 75%, #ccc 75%), linear-gradient(-45deg, transparent 75%, #ccc 75%);
        background-size: 10px 10px;
    }
    input[type="color"] {
        -webkit-appearance: none;
        border: none;
        width: 32px; height: 32px;
        padding: 0;
        background: none;
        cursor: pointer;
    }
    input[type="color"]::-webkit-color-swatch-wrapper { padding: 0; }
    input[type="color"]::-webkit-color-swatch { border: 2px solid rgba(255,255,255,0.3); border-radius: 50%; }


    @media (max-width: 480px) {
        body { padding: 15px; align-items: flex-start; padding-top: 40px; }
        .card { padding: 20px; max-width: 100%; }
        h1 { font-size: 22px; }
        .subtitle { font-size: 13px; margin-bottom: 20px; }
        .upload-area { padding: 25px 15px; }
        .upload-area i { font-size: 32px !important; margin-bottom: 10px !important; }
        .btn { padding: 12px; font-size: 15px; }
    }
</style>
</head>
<body>

<div class="orb orb-1"></div>
<div class="orb orb-2"></div>

<div class="card">
    <h1>TECHVIMAN Background Remover</h1>
    <p class="subtitle">
        Upload an image to remove background instantly with 
        <span style="color: #ec4899; font-family: 'Courier New', monospace; font-weight: bold;">high quality</span>.
    </p>

    <form id="uploadForm">
        <label class="upload-area" id="dropZone">
            <i class="fas fa-cloud-upload-alt" style="font-size: 42px; color: #94a3b8; margin-bottom: 12px;"></i>
            <h3>Tap to Upload Image</h3>
            <input type="file" id="fileInput" accept="image/*" hidden required>
        </label>

        <div class="preview-container" id="previewContainer">
            <img id="previewImage" src="">
            <div class="loader" id="loader">
                <div class="spinner"></div>
                <span>Processing...</span>
            </div>
        </div>
        
        <div class="controls-container" id="controlsContainer">
            <div class="control-row">
                <button type="button" class="btn secondary-btn" id="toggleBtn">Show Original</button>
            </div>
            
            <div class="control-row" id="colorControls">
                <span style="font-size: 14px; color: #94a3b8;">Background:</span>
                <div class="color-btn transparent-btn selected" data-color="transparent" title="Transparent"></div>
                <div class="color-btn" style="background-color: #ffffff;" data-color="#ffffff" title="White"></div>
                <div class="color-btn" style="background-color: #000000;" data-color="#000000" title="Black"></div>
                <div class="color-btn" style="background-color: #ec4899;" data-color="#ec4899" title="Pink"></div>
                <div class="color-btn" style="background-color: #6366f1;" data-color="#6366f1" title="Blue"></div>
                <input type="color" id="colorPicker" title="Custom Color">
            </div>
        </div>

        <button type="submit" class="btn" id="submitBtn">
            <i class="fas fa-magic"></i> Remove Background
        </button>
    </form>
</div>

<script>
    const fileInput = document.getElementById('fileInput');
    const previewContainer = document.getElementById('previewContainer');
    const previewImage = document.getElementById('previewImage');
    const loader = document.getElementById('loader');
    const submitBtn = document.getElementById('submitBtn');
    const dropZone = document.getElementById('dropZone');
    const controlsContainer = document.getElementById('controlsContainer');
    const toggleBtn = document.getElementById('toggleBtn');
    const colorBtns = document.querySelectorAll('.color-btn');
    const colorPicker = document.getElementById('colorPicker');
    const colorControls = document.getElementById('colorControls');

    let originalUrl = '';
    let processedUrl = '';
    let isShowingOriginal = false;

    // --- Event Listeners for Controls ---
    
    // Toggle Before/After
    toggleBtn.addEventListener('click', () => {
        isShowingOriginal = !isShowingOriginal;
        if (isShowingOriginal) {
            previewImage.src = originalUrl;
            toggleBtn.textContent = "Show Result";
            previewImage.style.backgroundColor = 'transparent'; // hide bg color on original
            colorControls.style.opacity = '0.5';
            colorControls.style.pointerEvents = 'none';
        } else {
            previewImage.src = processedUrl;
            toggleBtn.textContent = "Show Original";
            // Re-apply selected background color
            const selectedBtn = document.querySelector('.color-btn.selected');
            if (selectedBtn) {
                previewImage.style.backgroundColor = selectedBtn.dataset.color;
            } else if (colorPicker.value) {
                previewImage.style.backgroundColor = colorPicker.value;
            }
             colorControls.style.opacity = '1';
             colorControls.style.pointerEvents = 'auto';
        }
    });

    // Color Preset Buttons
    colorBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            if (isShowingOriginal) return; // Disable if showing original
            colorBtns.forEach(b => b.classList.remove('selected'));
            btn.classList.add('selected');
            previewImage.style.backgroundColor = btn.dataset.color;
        });
    });

    // Color Picker
    colorPicker.addEventListener('input', (e) => {
        if (isShowingOriginal) return;
        colorBtns.forEach(b => b.classList.remove('selected'));
        previewImage.style.backgroundColor = e.target.value;
    });


    // Handle File Selection
    const handleFile = (file) => {
        if (file) {
            originalUrl = URL.createObjectURL(file);
            previewImage.src = originalUrl;
            previewContainer.style.display = 'block';
            dropZone.style.display = 'none'; 
            controlsContainer.style.display = 'none'; // Hide controls on new upload
            
            submitBtn.innerHTML = '<i class="fas fa-magic"></i> Remove Background';
            submitBtn.type = 'submit';
            submitBtn.onclick = null;
            previewImage.style.backgroundColor = 'transparent';
        }
    };

    fileInput.addEventListener('change', (e) => handleFile(e.target.files[0]));
    dropZone.addEventListener('dragover', (e) => e.preventDefault());
    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        if(e.dataTransfer.files.length) {
            fileInput.files = e.dataTransfer.files;
            handleFile(e.dataTransfer.files[0]);
        }
    });

    // Handle Form Submit (Backend Call)
    document.getElementById('uploadForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        if (!fileInput.files[0]) return;

        loader.style.display = 'flex';
        submitBtn.disabled = true;
        
        const formData = new FormData();
        formData.append('file', fileInput.files[0]);

        try {
            const response = await fetch('/remove-bg', { method: 'POST', body: formData });
            if (response.ok) {
                const blob = await response.blob();
                processedUrl = URL.createObjectURL(blob);
                
                // Show result and controls
                previewImage.src = processedUrl;
                controlsContainer.style.display = 'flex';
                
                // Reset states
                isShowingOriginal = false;
                toggleBtn.textContent = "Show Original";
                colorControls.style.opacity = '1';
                colorControls.style.pointerEvents = 'auto';
                document.querySelector('.transparent-btn').click(); // Default to transparent

                // Setup Download Button with Canvas for BG composition
                submitBtn.innerHTML = '<i class="fas fa-download"></i> Download Image';
                submitBtn.style.background = 'linear-gradient(135deg, #10b981, #059669)'; 
                submitBtn.type = 'button';
                
                submitBtn.onclick = () => {
                    // 1. Create a canvas
                    const canvas = document.createElement('canvas');
                    const ctx = canvas.getContext('2d');
                    const img = previewImage;

                    // 2. Set canvas size to match image
                    canvas.width = img.naturalWidth;
                    canvas.height = img.naturalHeight;

                    // 3. Fill with selected background color
                    const bgColor = img.style.backgroundColor;
                    if (bgColor && bgColor !== 'transparent') {
                        ctx.fillStyle = bgColor;
                        ctx.fillRect(0, 0, canvas.width, canvas.height);
                    }

                    // 4. Draw the foreground image on top
                    ctx.drawImage(img, 0, 0);

                    // 5. Trigger download
                    const link = document.createElement('a');
                    link.download = 'TECHVIMAN.png';
                    link.href = canvas.toDataURL('image/png');
                    link.click();
                };

            } else {
                alert("Error processing image.");
            }
        } catch (error) {
            console.error(error);
            alert("Failed to connect to server.");
        } finally {
            loader.style.display = 'none';
            submitBtn.disabled = false;
        }
    });
</script>

</body>
</html>
"""

# ---------------- BACKEND ----------------
# @app.post("/remove-bg")
# async def remove_bg(file: UploadFile = File(...)):
#     image_bytes = await file.read()
#     output_bytes = remove(image_bytes)
#     return Response(content=output_bytes, media_type="image/png")


import asyncio
from fastapi import HTTPException

@app.post("/remove-bg")
async def remove_bg(file: UploadFile = File(...)):
    if not file.content_type.startswith("image/"):
        raise HTTPException(400, "Only image files allowed")

    image_bytes = await file.read()

    # 🔴 HARD LIMIT (very important)
    if len(image_bytes) > 2_000_000:  # 2 MB
        raise HTTPException(
            413,
            "Image too large. Please upload an image under 2MB."
        )

    try:
        # 🔴 run rembg in background thread
        output_bytes = await asyncio.to_thread(
            remove,
            image_bytes,
            alpha_matting=False
        )
        return Response(content=output_bytes, media_type="image/png")

    except Exception as e:
        print("REMBG ERROR:", e)
        raise HTTPException(500, "Error processing image")






if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)