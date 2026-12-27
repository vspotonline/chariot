import io, subprocess, tempfile, threading, uuid
import soundfile as sf
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from maya3 import Maya3TTS

app = FastAPI()
tts = Maya3TTS.from_pretrained("maya-research/maya2-native", max_seats=1)
lock = threading.Lock()  # one GPU, one request at a time

@app.get("/")
def home():
    return FileResponse("chariot-voice-clone.html")

@app.get("/manifest.json")
def manifest():
    return {"name": "Chariot voice cloning", "short_name": "Chariot", "start_url": ".",
            "display": "standalone", "background_color": "#eef1fb", "theme_color": "#3d35c9",
            "icons": [{"src": "icon.png", "sizes": "512x512", "type": "image/png"}]}

@app.get("/icon.png")
def icon():
    return FileResponse("icon.png")

@app.post("/clone")
def clone(sample: UploadFile = File(...), text: str = Form(...), language: str = Form(...),
          ref_text: str = Form(...), ref_lang: str = Form(...), consent: str = Form(...)):
    if consent != "true":
        raise HTTPException(400, "Permission is required")
    with tempfile.TemporaryDirectory() as d, lock:
        src, wav = f"{d}/in", f"{d}/ref.wav"
        with open(src, "wb") as f:
            f.write(sample.file.read())
        subprocess.run(["ffmpeg", "-y", "-i", src, "-ac", "1", "-ar", "24000", wav], check=True)
        name = uuid.uuid4().hex
        tts.register_voice(name, ref_audio=wav, ref_text=ref_text, lang=ref_lang)
        audio = tts.generate(text, lang=language, voice=name, normalize=True)
    out = io.BytesIO()
    sf.write(out, audio, 24000, format="WAV")
    return Response(out.getvalue(), media_type="audio/wav")
