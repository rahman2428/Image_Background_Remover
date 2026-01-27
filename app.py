from fastapi import FastAPI, UploadFile, File, Response
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.concurrency import run_in_threadpool
from rembg import remove
import uvicorn

app = FastAPI()

# ---------------- FRONTEND ----------------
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
        --glass: rgba(30, 41, 59, 0.95);
        --border: rgba(255, 255, 255, 0.1);
        --text: #f8fafc;
        --bg-dark: #0f172a;
        --error: #ef4444;
        --success: #10b981;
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
        flex-direction: column; 
        align-items: center;
        color: var(--text);
        overflow-x: hidden;
    }

    /* --- TOAST NOTIFICATION STYLES --- */
    .toast-container {
        position: fixed;
        top: 20px;
        right: 20px;
        z-index: 9999;
        display: flex;
        flex-direction: column;
        gap: 15px;
        pointer-events: none; /* Let clicks pass through if empty */
    }

    .toast {
        pointer-events: auto;
        background: rgba(15, 23, 42, 0.9);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid var(--border);
        border-left: 4px solid var(--primary);
        padding: 16px 24px;
        border-radius: 12px;
        color: white;
        box-shadow: 0 10px 40px rgba(0,0,0,0.5);
        display: flex;
        align-items: center;
        gap: 15px;
        min-width: 320px;
        max-width: 400px;
        transform: translateX(150%);
        transition: transform 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275), opacity 0.4s ease;
        opacity: 0;
        font-size: 14px;
        font-weight: 500;
    }

    .toast.show {
        transform: translateX(0);
        opacity: 1;
    }

    .toast.error { border-left-color: var(--error); }
    .toast.error i { color: var(--error); }
    
    .toast.success { border-left-color: var(--success); }
    .toast.success i { color: var(--success); }

    .toast-content { flex: 1; }
    .toast-title { font-weight: 700; font-size: 15px; margin-bottom: 2px; display: block; }
    .toast-msg { color: #94a3b8; font-size: 13px; }

    /* --- CARD STYLES --- */
    .card {
        width: 100%;
        max-width: 550px;
        padding: 30px;
        background: var(--glass);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border: 1px solid var(--border);
        border-radius: 24px;
        box-shadow: 0 20px 40px rgba(0,0,0,0.4);
        text-align: center;
        margin: auto; 
        margin-top: 60px; 
        margin-bottom: 60px;
    }

    h1 { font-size: 26px; font-weight: 700; margin-bottom: 8px; }
    .subtitle { color: #94a3b8; font-size: 14px; margin-bottom: 25px; }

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
    }
    .upload-area:hover { border-color: var(--primary); background: rgba(99, 102, 241, 0.1); }
    
    .preview-container {
        margin-top: 20px;
        display: none;
        position: relative;
        border-radius: 16px;
        overflow: hidden;
        border: 1px solid var(--border);
        background-image: linear-gradient(45deg, #ccc 25%, transparent 25%), linear-gradient(-45deg, #ccc 25%, transparent 25%), linear-gradient(45deg, transparent 75%, #ccc 75%), linear-gradient(-45deg, transparent 75%, #ccc 75%);
        background-size: 20px 20px;
        background-color: #fff;
        width: 100%;
    }
    
    #bgLayer {
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        z-index: 1;
        background-size: cover;
        background-position: center;
        background-repeat: no-repeat;
        transition: all 0.3s ease;
    }

    #previewImage {
        position: relative;
        width: 100%;
        height: auto;
        display: block;
        z-index: 2;
    }

    .loader {
        position: absolute; inset: 0;
        background: rgba(0,0,0,0.8);
        backdrop-filter: blur(5px);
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
        cursor: pointer;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 8px;
        font-size: 16px;
    }
    .btn:disabled { opacity: 0.7; cursor: not-allowed; }

    .controls-container {
        display: none;
        margin-top: 20px;
        flex-direction: column;
        gap: 15px;
        padding-top: 15px;
        border-top: 1px solid var(--border);
    }
    
    .tabs { display: flex; gap: 10px; justify-content: center; margin-bottom: 10px; }
    .tab-btn {
        background: rgba(255,255,255,0.1);
        border: 1px solid rgba(255,255,255,0.2);
        padding: 8px 16px;
        font-size: 13px;
        border-radius: 8px;
        color: white;
        cursor: pointer;
    }
    .tab-btn.active { background: var(--primary); border-color: var(--primary); }
    .tab-btn:hover { background: var(--secondary); border-color: var(--secondary); }

    .control-group { display: none; flex-wrap: wrap; gap: 10px; justify-content: center; align-items: center; }
    .control-group.active { display: flex; }

    .color-btn {
        width: 32px; height: 32px;
        border-radius: 50%;
        border: 2px solid rgba(255,255,255,0.2);
        cursor: pointer;
        transition: transform 0.2s;
        position: relative;
    }
    .color-btn:hover { transform: scale(1.1); }
    .color-btn.selected { border-color: white; box-shadow: 0 0 0 2px var(--primary); }
    
    .gradient-btn {
        width: 32px; height: 32px;
        border-radius: 50%;
        border: 2px solid rgba(255,255,255,0.2);
        cursor: pointer;
    }
    
    .blur-slider-container { width: 100%; display: flex; align-items: center; gap: 10px; padding: 0 20px; }
    input[type=range] { flex: 1; accent-color: var(--primary); }

    .custom-upload-btn {
        background: rgba(255,255,255,0.1);
        padding: 8px 12px;
        border-radius: 8px;
        font-size: 12px;
        cursor: pointer;
        border: 1px solid rgba(255,255,255,0.2);
        display: flex;
        align-items: center;
        gap: 5px;
    }
    .custom-upload-btn:hover { background: rgba(255,255,255,0.2); }

    .action-row { display: flex; gap: 10px; justify-content: center; margin-top: 10px; }
    .secondary-btn {
        background: rgba(255,255,255,0.1);
        border: 1px solid rgba(255,255,255,0.2);
        padding: 8px 16px;
        font-size: 13px;
        border-radius: 8px;
        color: white;
        cursor: pointer;
    }

    .saas-footer {
        width: 100%;
        background: rgba(15, 23, 42, 0.6);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border-top: 1px solid rgba(255,255,255,0.05);
        padding: 60px 20px 30px;
        margin-top: auto; 
        color: #cbd5e1;
    }
    .footer-top { display: flex; justify-content: center; margin-bottom: 50px; }
    .rating-box {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.1);
        padding: 12px 24px;
        border-radius: 50px;
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 15px;
        font-size: 14px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }
    .rating-title { display: flex; align-items: center; gap: 8px; font-weight: 600; color: #fff; }
    .footer-links {
        max-width: 1100px;
        margin: 0 auto;
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 40px;
        margin-bottom: 60px;
        text-align: left;
    }
    @media (max-width: 600px) { .footer-links { text-align: center; } }
    .footer-col h4 {
        color: #fff;
        font-size: 15px;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 20px;
        font-weight: 700;
    }
    .footer-col a {
        display: block;
        color: #94a3b8;
        text-decoration: none;
        margin-bottom: 12px;
        font-size: 14px;
        transition: all 0.2s;
    }
    .footer-col a:hover { color: var(--primary); transform: translateX(2px); }
    .footer-bottom {
        text-align: center;
        padding-top: 30px;
        border-top: 1px solid rgba(255,255,255,0.05);
        font-size: 13px;
        color: #64748b;
    }
    .footer-bottom strong { color: #94a3b8; font-weight: 600; }
</style>
</head>
<body>

<div id="toast-container" class="toast-container"></div>

<div class="card">
    <h1>TECHVIMAN BG Remover & Editor</h1>
    <p class="subtitle">Remove background & Add Custom/Blur/Gradient BG</p>

    <form id="uploadForm">
        <label class="upload-area" id="dropZone">
            <i class="fas fa-cloud-upload-alt" style="font-size: 42px; color: #94a3b8; margin-bottom: 12px;"></i>
            <h3>Tap to Upload Image</h3>
            <input type="file" id="fileInput" accept="image/*" hidden required>
        </label>

        <div class="preview-container" id="previewContainer">
            <div id="bgLayer"></div>
            <img id="previewImage" src="">
            
            <div class="loader" id="loader">
                <div class="spinner"></div>
                <span>Processing...</span>
            </div>
        </div>
        
        <div class="controls-container" id="controlsContainer">
            <div class="action-row">
                <button type="button" class="secondary-btn" id="toggleBtn">Show Original</button>
            </div>

            <div class="tabs">
                <button type="button" class="tab-btn active" onclick="switchTab('colors')">Colors</button>
                <button type="button" class="tab-btn" onclick="switchTab('gradients')">Gradients</button>
                <button type="button" class="tab-btn" onclick="switchTab('image')">Image / Blur</button>
            </div>

            <div id="tab-colors" class="control-group active">
                <div class="color-btn selected" style="background: transparent; background-image: linear-gradient(45deg, #999 25%, transparent 25%), linear-gradient(-45deg, #999 25%, transparent 25%); background-size: 10px 10px;" data-type="color" data-val="transparent" title="Transparent"></div>
                <div class="color-btn" style="background: #ffffff;" data-type="color" data-val="#ffffff"></div>
                <div class="color-btn" style="background: #000000;" data-type="color" data-val="#000000"></div>
                <div class="color-btn" style="background: #f87171;" data-type="color" data-val="#f87171"></div>
                <div class="color-btn" style="background: #fbbf24;" data-type="color" data-val="#fbbf24"></div>
                <div class="color-btn" style="background: #4ade80;" data-type="color" data-val="#4ade80"></div>
                <div class="color-btn" style="background: #60a5fa;" data-type="color" data-val="#60a5fa"></div>
                <input type="color" id="customColorPicker" style="width:32px; height:32px; border:none; background:transparent; cursor:pointer;">
            </div>

            <div id="tab-gradients" class="control-group">
                <div class="gradient-btn" style="background: linear-gradient(to right, #ff7e5f, #feb47b);" data-type="gradient" data-val="linear-gradient(to right, #ff7e5f, #feb47b)"></div>
                <div class="gradient-btn" style="background: linear-gradient(to right, #6a11cb, #2575fc);" data-type="gradient" data-val="linear-gradient(to right, #6a11cb, #2575fc)"></div>
                <div class="gradient-btn" style="background: linear-gradient(to right, #00c6ff, #0072ff);" data-type="gradient" data-val="linear-gradient(to right, #00c6ff, #0072ff)"></div>
                <div class="gradient-btn" style="background: linear-gradient(to right, #f12711, #f5af19);" data-type="gradient" data-val="linear-gradient(to right, #f12711, #f5af19)"></div>
                <div class="gradient-btn" style="background: linear-gradient(to right, #43cea2, #185a9d);" data-type="gradient" data-val="linear-gradient(to right, #43cea2, #185a9d)"></div>
                <div class="gradient-btn" style="background: linear-gradient(to right, #ff512f, #dd2476);" data-type="gradient" data-val="linear-gradient(to right, #ff512f, #dd2476)"></div>
                <div class="gradient-btn" style="background: radial-gradient(circle, #3f2b96 0%, #a8c0ff 100%);" data-type="gradient" data-val="radial-gradient(circle, #3f2b96 0%, #a8c0ff 100%)"></div>
                <div class="gradient-btn" style="background: radial-gradient(circle, #ffafbd 0%, #ffc3a0 100%);" data-type="gradient" data-val="radial-gradient(circle, #ffafbd 0%, #ffc3a0 100%)"></div>
                <div class="gradient-btn" style="background: radial-gradient(circle, #2193b0 0%, #6dd5ed 100%);" data-type="gradient" data-val="radial-gradient(circle, #2193b0 0%, #6dd5ed 100%)"></div>
                <div class="gradient-btn" style="background: radial-gradient(circle, #cc2b5e 0%, #753a88 100%);" data-type="gradient" data-val="radial-gradient(circle, #cc2b5e 0%, #753a88 100%)"></div>
            </div>

            <div id="tab-image" class="control-group">
                <label class="custom-upload-btn">
                    <i class="fas fa-image"></i> Upload BG
                    <input type="file" id="bgInput" accept="image/*" hidden>
                </label>
                <div style="width: 100%; height: 1px; background: var(--border); margin: 5px 0;"></div>
                <div class="blur-slider-container">
                    <span style="font-size: 12px; color: #ccc;">Blur Original:</span>
                    <input type="range" id="blurRange" min="0" max="20" value="0">
                </div>
            </div>
        </div>

        <button type="submit" class="btn" id="submitBtn">
            <i class="fas fa-magic"></i> Remove Background
        </button>
    </form>
</div>

<footer class="saas-footer">
    <div class="footer-top">
        <div class="rating-box">
            <div class="rating-title">Powered by TECHVIMAN</div>
        </div>
    </div>
    <div class="footer-links">
        <div class="footer-col">
            <h4>Learn more</h4>
            <a href="#">All features</a>
            <a href="#">Photographers</a>
            <a href="#">Marketing</a>
        </div>
        <div class="footer-col">
            <h4>Tools & API</h4>
            <a href="#">API Documentation</a>
            <a href="#">Integrations</a>
        </div>
        <div class="footer-col">
            <h4>Support</h4>
            <a href="#">Help & FAQs</a>
            <a href="#">Contact us</a>
        </div>
        <div class="footer-col">
            <h4>Company</h4>
            <a href="#">Blog</a>
            <a href="#">About us</a>
        </div>
    </div>
    <div class="footer-bottom">
        © 2026 <strong>AI BG Remover & Editor</strong> · Powered by TECHVIMAN
    </div>
</footer>

<script>
    const fileInput = document.getElementById('fileInput');
    const bgInput = document.getElementById('bgInput');
    const previewContainer = document.getElementById('previewContainer');
    const previewImage = document.getElementById('previewImage');
    const bgLayer = document.getElementById('bgLayer');
    const loader = document.getElementById('loader');
    const submitBtn = document.getElementById('submitBtn');
    const dropZone = document.getElementById('dropZone');
    const controlsContainer = document.getElementById('controlsContainer');
    const toggleBtn = document.getElementById('toggleBtn');
    const blurRange = document.getElementById('blurRange');
    const customColorPicker = document.getElementById('customColorPicker');

    let originalUrl = '';
    let processedUrl = '';
    let customBgUrl = ''; 
    let isShowingOriginal = false;
    let currentBg = { type: 'color', value: 'transparent', blur: 0 };

    /* --- TOAST NOTIFICATION LOGIC --- */
    function showToast(message, type = 'info') {
        const container = document.getElementById('toast-container');
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        
        let icon = 'fa-info-circle';
        let title = 'Info';
        
        if (type === 'error') { icon = 'fa-exclamation-circle'; title = 'Error'; }
        if (type === 'success') { icon = 'fa-check-circle'; title = 'Success'; }

        toast.innerHTML = `
            <i class="fas ${icon}" style="font-size: 24px;"></i>
            <div class="toast-content">
                <span class="toast-title">${title}</span>
                <span class="toast-msg">${message}</span>
            </div>
        `;
        
        container.appendChild(toast);
        
        // Trigger animation
        requestAnimationFrame(() => {
            toast.classList.add('show');
        });

        // Remove after 3.5s
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => toast.remove(), 400); 
        }, 3500);
    }

    window.switchTab = (tabName) => {
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.control-group').forEach(g => g.classList.remove('active'));
        
        const btns = document.querySelectorAll('.tab-btn');
        if(tabName === 'colors') btns[0].classList.add('active');
        if(tabName === 'gradients') btns[1].classList.add('active');
        if(tabName === 'image') btns[2].classList.add('active');

        document.getElementById('tab-' + tabName).classList.add('active');
    };

    const updateBackground = () => {
        if (isShowingOriginal) {
            bgLayer.style.background = 'none';
            bgLayer.style.backdropFilter = 'none';
            return;
        }
        bgLayer.style.backgroundImage = 'none';
        bgLayer.style.backgroundColor = 'transparent';
        bgLayer.style.filter = 'none';
        bgLayer.style.transform = 'scale(1)'; 
        bgLayer.style.backgroundSize = 'cover';
        bgLayer.style.backgroundPosition = 'center';

        if (currentBg.type === 'color') {
            bgLayer.style.backgroundColor = currentBg.value;
        } 
        else if (currentBg.type === 'gradient') {
            bgLayer.style.backgroundImage = currentBg.value;
        } 
        else if (currentBg.type === 'image') {
            const imgUrl = currentBg.value === 'original' ? originalUrl : currentBg.value;
            bgLayer.style.backgroundImage = `url(${imgUrl})`;
            if (currentBg.blur > 0) {
                bgLayer.style.filter = `blur(${currentBg.blur}px)`;
                bgLayer.style.transform = 'scale(1.1)'; 
            }
        }
    };

    document.querySelectorAll('[data-type]').forEach(btn => {
        btn.addEventListener('click', (e) => {
            document.querySelectorAll('[data-type]').forEach(b => b.classList.remove('selected'));
            if(btn.classList.contains('color-btn')) btn.classList.add('selected');

            currentBg.type = btn.dataset.type;
            currentBg.value = btn.dataset.val;
            currentBg.blur = 0;
            blurRange.value = 0;
            updateBackground();
        });
    });

    customColorPicker.addEventListener('input', (e) => {
        currentBg.type = 'color';
        currentBg.value = e.target.value;
        updateBackground();
    });

    bgInput.addEventListener('change', (e) => {
        if (e.target.files && e.target.files[0]) {
            customBgUrl = URL.createObjectURL(e.target.files[0]);
            currentBg.type = 'image';
            currentBg.value = customBgUrl;
            updateBackground();
            showToast("Custom background loaded", "success");
        }
    });

    blurRange.addEventListener('input', (e) => {
        if (currentBg.type !== 'image') {
            currentBg.type = 'image';
            currentBg.value = customBgUrl || 'original';
        }
        if (currentBg.value === 'original' && !originalUrl) return;

        currentBg.blur = e.target.value;
        updateBackground();
    });

    toggleBtn.addEventListener('click', () => {
        isShowingOriginal = !isShowingOriginal;
        if (isShowingOriginal) {
            previewImage.src = originalUrl;
            toggleBtn.textContent = "Show Result";
            bgLayer.style.display = 'none';
        } else {
            previewImage.src = processedUrl;
            toggleBtn.textContent = "Show Original";
            bgLayer.style.display = 'block';
            updateBackground();
        }
    });

    const handleFile = (file) => {
        if (file) {
            originalUrl = URL.createObjectURL(file);
            previewImage.src = originalUrl;
            previewContainer.style.display = 'block';
            dropZone.style.display = 'none'; 
            controlsContainer.style.display = 'none';
            
            submitBtn.innerHTML = '<i class="fas fa-magic"></i> Remove Background';
            submitBtn.type = 'submit';
            submitBtn.onclick = null;
            
            bgLayer.style.background = 'none';
            currentBg = { type: 'color', value: 'transparent', blur: 0 };
            customBgUrl = ''; 
            blurRange.value = 0;
            
            showToast("Image loaded successfully!", "success");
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
                
                previewImage.src = processedUrl;
                controlsContainer.style.display = 'flex';
                
                isShowingOriginal = false;
                toggleBtn.textContent = "Show Original";
                bgLayer.style.display = 'block';
                
                showToast("Background removed successfully!", "success");

                submitBtn.innerHTML = '<i class="fas fa-download"></i> Download Image';
                submitBtn.style.background = 'linear-gradient(135deg, #10b981, #059669)'; 
                submitBtn.type = 'button';
                
                submitBtn.onclick = async () => {
                    const canvas = document.createElement('canvas');
                    const ctx = canvas.getContext('2d');
                    
                    const fgImg = new Image();
                    fgImg.src = processedUrl;
                    await fgImg.decode();

                    canvas.width = fgImg.naturalWidth;
                    canvas.height = fgImg.naturalHeight;

                    // Draw Background
                    if (currentBg.type === 'color') {
                        if (currentBg.value !== 'transparent') {
                            ctx.fillStyle = currentBg.value;
                            ctx.fillRect(0, 0, canvas.width, canvas.height);
                        }
                    } 
                    else if (currentBg.type === 'gradient') {
                        const colors = currentBg.value.match(/#[a-fA-F0-9]{6}/g) || ['#ffffff', '#000000'];
                        let grd;
                        if (currentBg.value.includes('radial')) {
                             const cx = canvas.width / 2;
                             const cy = canvas.height / 2;
                             const radius = Math.max(canvas.width, canvas.height) / 2;
                             grd = ctx.createRadialGradient(cx, cy, 0, cx, cy, radius);
                        } else {
                             grd = ctx.createLinearGradient(0, 0, canvas.width, 0);
                        }
                        colors.forEach((color, index) => {
                            grd.addColorStop(index / (colors.length - 1), color);
                        });
                        ctx.fillStyle = grd;
                        ctx.fillRect(0,0, canvas.width, canvas.height);
                    }
                    else if (currentBg.type === 'image') {
                        const bgImgSrc = (currentBg.value === 'original') ? originalUrl : currentBg.value;
                        const bgImg = new Image();
                        bgImg.src = bgImgSrc;
                        await bgImg.decode();

                        if (currentBg.blur > 0) {
                            ctx.filter = `blur(${currentBg.blur * 2}px)`; 
                        }
                        
                        const canvasRatio = canvas.width / canvas.height;
                        const bgRatio = bgImg.naturalWidth / bgImg.naturalHeight;
                        let renderW, renderH, offsetX, offsetY;

                        if (canvasRatio > bgRatio) {
                            renderW = canvas.width;
                            renderH = bgImg.naturalHeight * (canvas.width / bgImg.naturalWidth);
                            offsetX = 0;
                            offsetY = (canvas.height - renderH) / 2;
                        } else {
                            renderW = bgImg.naturalWidth * (canvas.height / bgImg.naturalHeight);
                            renderH = canvas.height;
                            offsetX = (canvas.width - renderW) / 2;
                            offsetY = 0;
                        }

                        ctx.drawImage(bgImg, offsetX, offsetY, renderW, renderH);
                        ctx.filter = 'none'; 
                    }

                    // Draw Foreground
                    ctx.drawImage(fgImg, 0, 0);

                    // Download
                    const link = document.createElement('a');
                    link.download = 'TECHVIMAN_BG_edited.png';
                    link.href = canvas.toDataURL('image/png');
                    link.click();
                    
                    showToast("Download started!", "success");
                };

            } else {
                let errorMsg = "Error processing image.";
                try {
                    const errorData = await response.json();
                    if (errorData.detail) errorMsg = errorData.detail;
                } catch (e) {}
                
                // REPLACED ALERT WITH TOAST
                showToast(errorMsg, "error");
            }
        } catch (error) {
            console.error(error);
            showToast("Failed to connect to server.", "error");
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
@app.post("/remove-bg")
async def remove_bg(file: UploadFile = File(...)):
    # 1. READ FILE
    image_bytes = await file.read()

    # 2. CHECK SIZE (20MB Limit)
    MAX_SIZE = 20 * 1024 * 1024
    if len(image_bytes) > MAX_SIZE:
        return JSONResponse(
            status_code=413, 
            content={"detail": "File too large (Max 20MB)"}
        )

    # 3. PROCESS
    try:
        output_bytes = await run_in_threadpool(remove, image_bytes)
        return Response(content=output_bytes, media_type="image/png")
    except Exception as e:
        return JSONResponse(status_code=500, content={"detail": "Failed to remove background."})

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)