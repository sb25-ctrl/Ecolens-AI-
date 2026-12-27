from __future__ import annotations

import os
import time
from collections import Counter

import cv2
import pandas as pd
import streamlit as st

from eco_data import ECO_DATA


MODEL_PATH = "yolov8s-worldv2.pt"
CONFIDENCE_THRESHOLD = 0.25
DETECTION_IMAGE_SIZE = 640
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
ANALYTICS_REFRESH_SECONDS = 1.0
DETECTION_CLASSES = list(ECO_DATA)

st.set_page_config(page_title="EcoLens AI", page_icon="🌱", layout="wide")


@st.cache_resource
def load_model():
    from ultralytics import YOLO

    model = YOLO(MODEL_PATH)
    model.set_classes(DETECTION_CLASSES)
    return model


def build_summary(item_counts: Counter) -> tuple[int, int, list[dict[str, object]]]:
    total_co2 = 0
    total_saved = 0
    rows = []
    for label, count in item_counts.items():
        item = ECO_DATA[label]
        total_co2 += item["co2_g"] * count
        total_saved += item["saved_g"] * count
        rows.append(
            {
                "Item": item["name"],
                "Count": count,
                "Footprint (g CO₂e)": item["co2_g"] * count,
                "Potential saved (g)": item["saved_g"] * count,
                "Recommended bin": item["bin"],
                "Greener swap": item["swap"],
            }
        )
    return total_co2, total_saved, rows


def stop_camera() -> None:
    st.session_state["camera_enabled"] = False


def render_analytics(item_counts: Counter, mode: str) -> None:
    total_co2, total_saved, rows = build_summary(item_counts)
    if not item_counts:
        st.info("No supported items detected yet. Show an item to the camera or use Demo Simulation Mode.")
        return

    st.metric("Items recognized", sum(item_counts.values()))
    if mode == "Footprint & Eco-Swap Mode":
        st.metric("Estimated lifecycle footprint", f"{total_co2:,} g CO₂e")
        st.caption("Illustrative per-item estimates; actual product footprints vary.")
        for label, count in item_counts.items():
            item = ECO_DATA[label]
            st.markdown(f"**{count} × {item['name']}** — {item['co2_g'] * count:,} g CO₂e")
            st.write(f"♻️ Greener swap: {item['swap']}")
    else:
        st.metric("Potential CO₂e saved by better choices/sorting", f"{total_saved:,} g")
        for label, count in item_counts.items():
            item = ECO_DATA[label]
            st.markdown(f"**{item['name']} × {count}** → **{item['bin']}**")
            st.caption(
                f"Estimated recovery: {item['saved_g'] * count:,} g CO₂e. "
                "Check local waste rules before disposal."
            )
    with st.expander("Item details"):
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)


def render_forecast(users: int, daily_footprint_g: int, daily_saving_g: int) -> None:
    business_as_usual = daily_footprint_g * users * 365 / 1000
    with_ecolens = max(0, daily_footprint_g - daily_saving_g) * users * 365 / 1000
    annual_saving_kg = business_as_usual - with_ecolens
    chart_data = pd.DataFrame(
        {
            "Scenario": ["Business as Usual", "With EcoLens AI"],
            "Estimated CO₂e (kg / year)": [business_as_usual, with_ecolens],
        }
    ).set_index("Scenario")
    st.subheader("Community forecast")
    st.caption(
        "Illustrative forecast assumes the current detected/demo basket's potential "
        "daily savings per user are repeated for one year."
    )
    st.bar_chart(chart_data)
    st.metric("Potential community savings in one year", f"{annual_saving_kg:,.1f} kg CO₂e")


st.title("🌱 EcoLens AI")
st.markdown("### See everyday items. Make lower-carbon choices. Sort waste smarter.")
st.write(
    "EcoLens uses object detection to estimate item footprints, suggest greener swaps, "
    "and guide waste sorting. Estimates are educational approximations, not measured "
    "product declarations. Detection covers the supported everyday items, but cannot guarantee "
    "recognition of every object, color, shape, or viewing angle."
)

with st.sidebar:
    st.header("Controls")
    mode = st.radio(
        "Experience mode",
        ["Footprint & Eco-Swap Mode", "Smart Disposal & Recovery Mode"],
    )
    camera_enabled = st.checkbox("Start live webcam", key="camera_enabled")
    if camera_enabled:
        st.button("Stop live webcam", on_click=stop_camera)
    demo_enabled = st.checkbox("Demo Simulation Mode", value=not camera_enabled)
    users = st.slider("Community Forecast Scale", min_value=10, max_value=1000, value=100)

    demo_labels = list(ECO_DATA)
    selected_demo_items = st.multiselect(
        "Choose sample items",
        options=demo_labels,
        default=["bottle", "banana", "cell phone"],
        format_func=lambda label: ECO_DATA[label]["name"],
        disabled=not demo_enabled,
    )
    st.caption("When the webcam is off, selected demo items can still power the analytics.")

left, right = st.columns([1.6, 1])
with left:
    camera_status_panel = st.empty()
    camera_panel = st.empty()
with right:
    st.subheader("Live analytics")
    analytics_panel = st.empty()
    forecast_panel = st.empty()

detected_counts: Counter = Counter()
camera_running = False

if camera_enabled:
    if os.name != "nt":
        st.warning(
            "Live webcam capture is available only when EcoLens runs locally on Windows. "
            "An online host cannot access your computer's webcam through OpenCV; use Demo "
            "Simulation Mode in this deployment."
        )
        camera_enabled = False

if camera_enabled:
    capture = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    capture.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
    try:
        if not capture.isOpened():
            st.error("Webcam unavailable or blocked. Turn on Demo Simulation Mode to continue.")
            camera_panel.info("No webcam feed available.")
        else:
            camera_running = True
            model = load_model()
            camera_status_panel.caption("Live camera — press Stop live webcam in the sidebar to release it.")
            black_frame_count = 0
            last_analytics_update = 0.0
            while camera_running:
                try:
                    success, frame = capture.read()
                except cv2.error as exc:
                    st.error(f"OpenCV could not read the webcam frame: {exc}")
                    break
                if not success:
                    st.error(
                        "Could not read a webcam frame. Close other camera apps, check "
                        "the privacy shutter, then stop and restart the webcam."
                    )
                    break
                if not frame.any():
                    black_frame_count += 1
                    if black_frame_count >= 5:
                        st.error(
                            "The webcam is returning black frames. It may be in use by "
                            "another app (such as Meet or Zoom), or its privacy shutter "
                            "may be closed. Release it there, then restart the webcam."
                        )
                        break
                    continue
                black_frame_count = 0
                frame_height, frame_width = frame.shape[:2]
                camera_status_panel.caption(
                    f"Live camera input: {frame_width} × {frame_height} — "
                    "preview fills the enlarged left panel."
                )

                results = model.predict(
                    frame,
                    conf=CONFIDENCE_THRESHOLD,
                    imgsz=DETECTION_IMAGE_SIZE,
                    max_det=20,
                    verbose=False,
                )
                detected_counts = Counter()
                if results:
                    for box in results[0].boxes:
                        class_id = int(box.cls[0].item())
                        label = results[0].names[class_id]
                        if label in ECO_DATA:
                            detected_counts[label] += 1
                    annotated = results[0].plot()
                else:
                    annotated = frame

                camera_panel.image(
                    cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB),
                    channels="RGB",
                    width="stretch",
                )
                now = time.monotonic()
                if now - last_analytics_update >= ANALYTICS_REFRESH_SECONDS:
                    with analytics_panel.container():
                        render_analytics(detected_counts, mode)
                    footprint, savings, _ = build_summary(detected_counts)
                    with forecast_panel.container():
                        render_forecast(users, footprint, savings)
                    last_analytics_update = now
                time.sleep(0.08)
    finally:
        try:
            capture.release()
        except cv2.error as exc:
            st.warning(f"OpenCV reported an error while releasing the webcam: {exc}")
        if not st.session_state.get("camera_enabled", False):
            camera_panel.info("Webcam stopped and released.")
elif demo_enabled:
    detected_counts = Counter(selected_demo_items)
    with camera_panel.container():
        camera_status_panel.caption("Demo simulation — no live camera input.")
        st.info("Demo Simulation Mode is active. Select sample items in the sidebar.")
        st.markdown("#### 🥤 🍌 🍎 📱")
        st.caption("Demo items are simulated; no camera or network image is required.")
    with analytics_panel.container():
        render_analytics(detected_counts, mode)
    footprint, savings, _ = build_summary(detected_counts)
    with forecast_panel.container():
        render_forecast(users, footprint, savings)
else:
    camera_status_panel.caption("No camera feed is active.")
    camera_panel.info("Start the webcam or enable Demo Simulation Mode.")
    with analytics_panel.container():
        render_analytics(Counter(), mode)
    with forecast_panel.container():
        render_forecast(users, 0, 0)
