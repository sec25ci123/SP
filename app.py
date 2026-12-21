
import streamlit as st

st.set_page_config(
    page_title="SentraPulse",
    page_icon="🚨",
    layout="wide"
)

st.title("🚨 SentraPulse")
st.subheader("Smart Crowd Density Risk Prediction and Safety Alert System")

st.markdown("---")

st.header("Live Monitoring Dashboard")

col1, col2, col3 = st.columns(3)

col1.metric("Total Cameras", "6")
col2.metric("People Detected", "0")
col3.metric("Overall Risk", "LOW 🟢")

st.markdown("---")

st.header("Camera Monitoring")

cameras = st.columns(3)

for i, camera in enumerate(cameras):
    with camera:
        st.subheader(f"Camera {i+1}")
        st.info("Waiting for camera connection...")
        st.metric("People Count", 0)
        st.success("GREEN - LOW RISK")

st.markdown("---")

st.header("Crowd Safety Alerts")
st.success("All camera feeds are waiting for connection.")

st.header("Crowd Heatmap")
st.info("Heatmap will appear after camera connection.")

st.caption("SentraPulse | Predict risks early. Protect people faster.")
