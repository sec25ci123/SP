 
import streamlit as st
import cv2
import numpy as np
import tempfile
import os
import time
import plotly.express as px
from ultralytics import YOLO

st.set_page_config(
    page_title="SentraPulse AI",
    page_icon="🚨",
    layout="wide"
)

st.title("🚨 SentraPulse")
st.caption("Predict risks early. Protect people faster.")

@st.cache_resource
def load_model():
    return YOLO("yolo11n.pt")

st.sidebar.header("AI Configuration")
yellow_limit = st.sidebar.number_input(
    "Yellow alert people count", min_value=1, value=30
)
red_limit = st.sidebar.number_input(
    "Red alert people count", min_value=2, value=80
)

st.header("📹 Upload Camera Videos")

uploads = st.file_uploader(
    "Select up to 6 videos from your phone gallery",
    type=["mp4", "avi", "mov", "mkv"],
    accept_multiple_files=True
)

if uploads:
    if len(uploads) > 6:
        st.error("Please upload a maximum of 6 videos.")
    else:
        st.success(f"{len(uploads)} camera videos uploaded.")

        for i, video in enumerate(uploads):
            st.write(f"Camera {i+1}: {video.name}")

if st.button("🚀 START AI ANALYSIS", type="primary"):

    if not uploads:
        st.warning("Upload at least one camera video.")
    elif len(uploads) > 6:
        st.error("Maximum 6 videos allowed.")
    else:
        model = load_model()

        caps = []
        temp_paths = []
        counts = [[] for _ in uploads]
        heatmaps = [np.zeros((100, 100)) for _ in uploads]
        latest_images = [None for _ in uploads]

        progress = st.progress(0)
        status = st.empty()

        try:
            for video in uploads:
                suffix = os.path.splitext(video.name)[1] or ".mp4"
                temp = tempfile.NamedTemporaryFile(
                    delete=False, suffix=suffix
                )
                temp.write(video.getvalue())
                temp.close()
                temp_paths.append(temp.name)

                cap = cv2.VideoCapture(temp.name)
                caps.append(cap)

            total_frames = [
                int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                for cap in caps
            ]

            fps_values = [
                cap.get(cv2.CAP_PROP_FPS) or 25
                for cap in caps
            ]

            strides = [
                max(1, round(fps / 5))
                for fps in fps_values
            ]

            processed = [0] * len(caps)
            total_samples = sum(
                max(1, frames // stride)
                for frames, stride in zip(total_frames, strides)
            )

            done = 0
            start = time.time()

            # Process sampled frames from all videos in batches
            while True:
                batch = []
                camera_ids = []

                for i, cap in enumerate(caps):
                    if not cap.isOpened():
                        continue

                    frame = None

                    while True:
                        ret, current = cap.read()
                        if not ret:
                            break

                        frame_index = processed[i]
                        processed[i] += 1

                        if frame_index % strides[i] == 0:
                            frame = current
                            break

                    if frame is not None:
                        batch.append(frame)
                        camera_ids.append(i)

                if not batch:
                    break

                results = model.predict(
                    batch,
                    classes=[0],
                    conf=0.35,
                    imgsz=640,
                    verbose=False
                )

                for result, camera_id, frame in zip(
                    results, camera_ids, batch
                ):
                    people = len(result.boxes)
                    counts[camera_id].append(people)

                    h, w = frame.shape[:2]

                    if result.boxes is not None:
                        for box in result.boxes.xyxy.cpu().numpy():
                            x = int((box[0] + box[2]) / 2)
                            y = int((box[1] + box[3]) / 2)

                            hx = min(99, max(0, int(x / w * 100)))
                            hy = min(99, max(0, int(y / h * 100)))

                            heatmaps[camera_id][hy, hx] += 1

                    latest_images[camera_id] = cv2.cvtColor(
                        result.plot(), cv2.COLOR_BGR2RGB
                    )

                    done += 1

                progress.progress(
                    min(1.0, done / max(1, total_samples))
                )
                status.write(
                    f"Analysing videos... {done} sampled frames"
                )

            elapsed = time.time() - start

            st.success("AI analysis completed!")

            st.header("📊 Crowd Analysis")

            total_people = sum(
                max(values) if values else 0
                for values in counts
            )

            c1, c2, c3 = st.columns(3)
            c1.metric("Camera Inputs", len(uploads))
            c2.metric("Combined Peak Count", total_people)
            c3.metric("Analysis Time", f"{elapsed:.1f} sec")

            st.caption(
                "Combined peak count is the sum of each camera's "
                "individual peak; it may double-count people visible "
                "in multiple cameras."
            )

            st.header("🎥 Camera Results")

            for i in range(len(uploads)):
                with st.expander(
                    f"Camera {i+1} – {uploads[i].name}",
                    expanded=True
                ):
                    peak = max(counts[i]) if counts[i] else 0
                    average = (
                        sum(counts[i]) / len(counts[i])
                        if counts[i] else 0
                    )

                    if peak >= red_limit:
                        st.error("🔴 HIGH CROWD RISK")
                    elif peak >= yellow_limit:
                        st.warning("🟡 MODERATE CROWD RISK")
                    else:
                        st.success("🟢 LOW CROWD RISK")

                    a, b, c = st.columns(3)
                    a.metric("Peak People", peak)
                    b.metric("Average People", f"{average:.1f}")
                    c.metric("Samples Analysed", len(counts[i]))

                    if latest_images[i] is not None:
                        st.image(
                            latest_images[i],
                            caption="Latest analysed frame"
                        )

                    fig = px.imshow(
                        heatmaps[i],
                        color_continuous_scale="Hot",
                        title=f"Camera {i+1} Crowd Heatmap"
                    )
                    fig.update_layout(height=350)
                    st.plotly_chart(fig, use_container_width=True)

                    st.line_chart(counts[i])

            st.header("🚨 Safety Summary")

            high = sum(
                1 for values in counts
                if values and max(values) >= red_limit
            )

            moderate = sum(
                1 for values in counts
                if values
                and yellow_limit <= max(values) < red_limit
            )

            low = len(uploads) - high - moderate

            x, y, z = st.columns(3)
            x.metric("🟢 Low Risk Cameras", low)
            y.metric("🟡 Moderate Cameras", moderate)
            z.metric("🔴 High Risk Cameras", high)

            if high:
                st.error(
                    "🚨 ALERT: High crowd count detected. "
                    "Please inspect the affected camera areas."
                )
            elif moderate:
                st.warning("⚠️ Crowd monitoring attention required.")
            else:
                st.success("All cameras are within configured count limits.")

        finally:
            for cap in caps:
                cap.release()

            for path in temp_paths:
                if os.path.exists(path):
                    os.remove(path)

st.divider()
st.caption("SentraPulse | AI-powered crowd safety monitoring")
