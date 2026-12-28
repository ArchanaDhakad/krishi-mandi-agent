import os
import json
import shutil
from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.database import SessionLocal, WorkflowRun, init_db
from backend.workflow_engine import run_agentic_workflow

init_db()

app = FastAPI(title="कृषिमित्र AI - मंडी एवं परिवहन सहायक")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
app.mount("/static", StaticFiles(directory="frontend"), name="static")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def serve_frontend():
    return FileResponse("frontend/index.html")

@app.get("/api/history")
def get_recent_history(db: Session = Depends(get_db)):
    runs = (
        db.query(WorkflowRun)
        .filter(WorkflowRun.status == "COMPLETED")
        .order_by(WorkflowRun.id.desc())
        .limit(5)
        .all()
    )
    history = []
    for r in runs:
        ext = json.loads(r.extracted_data or "{}")
        analysis = json.loads(r.spoilage_analysis or "[]")
        best = analysis[0] if analysis else {}
        history.append({
            "id": r.id,
            "farmer_name": r.farmer_name,
            "crop": ext.get("crop", "फसल"),
            "quantity_kg": ext.get("quantity_kg", 0),
            "location": ext.get("location", ""),
            "best_mandi": best.get("mandi", ""),
            "net_profit": best.get("net_profit_solo", 0)
        })
    return history

@app.post("/api/analyze")
async def analyze_crop(
    farmer_name: str = Form("किसान भाई"),
    text_query: str = Form(""),
    lang_mode: str = Form("hi"),
    voice_speed: str = Form("normal"),
    audio: UploadFile = File(None),
    image: UploadFile = File(None),
    db: Session = Depends(get_db)
):
    run = WorkflowRun(farmer_name=farmer_name, status="INIT")
    db.add(run)
    db.commit()
    db.refresh(run)

    if audio and audio.filename:
        audio_ext = os.path.splitext(audio.filename)[1] or ".webm"
        audio_path = f"uploads/audio_{run.id}{audio_ext}"
        with open(audio_path, "wb") as buffer:
            shutil.copyfileobj(audio.file, buffer)
        run.audio_path = audio_path

    if image and image.filename:
        img_ext = os.path.splitext(image.filename)[1] or ".jpg"
        img_path = f"uploads/img_{run.id}{img_ext}"
        with open(img_path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)
        run.image_path = img_path

    db.commit()

    user_prefs = {
        "lang_mode": lang_mode,
        "voice_speed": voice_speed
    }

    try:
        completed_run = run_agentic_workflow(db, run.id, text_query, user_prefs)
        return {
            "run_id": completed_run.id,
            "status": completed_run.status,
            "extracted_data": json.loads(completed_run.extracted_data),
            "spoilage_analysis": json.loads(completed_run.spoilage_analysis),
            "pooling_result": json.loads(completed_run.pooling_result),
            "hindi_reply": completed_run.final_hindi_reply,
            "audio_url": f"/{completed_run.reply_audio_path}"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"त्रुटि ({run.status}): {str(e)}")