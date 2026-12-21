
from fastapi import FastAPI, UploadFile, File, HTTPException
from ultralytics import YOLO
import cv2
import numpy as np
import tempfile
import os

app = FastAPI(title="SentraPulse AI Server")

# Load the lightweight YOLO model
model = YOLO("yolo11n.pt")

@app.get("/")
def home():
    return {"status": "SentraPulse AI is running"}

@app.post("/analyze")
async def analyze_video(video: UploadFile = File(...)):
    if not video.content_type or not video.content_type.startswith("video/"):
        raise HTTPException(status_code=400, detail="Upload a video file")

    temp_path = None

    try:
        suffix = os.path.splitext(video.filename or "video.mp4")[1] or ".mp4"

        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp:
            temp_path = temp.name
            while chunk := await video.read(1024 * 1024):
                temp.write(chunk)

        cap = cv2.VideoCapture(temp_path)

        if not cap.isOpened():
            raise HTTPException(status_code=400, detail="Cannot read video")

        peak_count = 0
        frame_count = 0

        while True:
            success, frame = cap.read()

            if not success:
                break

            # Process every 15th frame to reduce server workload
            if frame_count % 15 == 0:
                results = model.predict(
                    frame,
                    classes=[0],
                    conf=0.35,
                    verbose=False
                )

                people = len(results[0].boxes)
                peak_count = max(peak_count, people)

            frame_count += 1

        cap.release()

        if frame_count == 0:
            raise HTTPException(status_code=400, detail="Video contains no readable frames")

        if peak_count < 10:
            risk = "GREEN"
        elif peak_count < 25:
            risk = "YELLOW"
        else:
            risk = "RED"

        return {
            "project": "SentraPulse",
            "total_frames": frame_count,
            "peak_people_detected": peak_count,
            "risk_level": risk,
            "message": "Video analysis completed"
        }

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

        await video.close()
      
