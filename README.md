<<<<<<< HEAD
# Ecolens-AI-
=======
EcoLens AI is a hackathon prototype for **Green AI — Waste Reduction & Carbon-Footprint Prediction**. It recognizes selected everyday objects through a webcam, estimates their lifecycle CO₂e footprint, suggests lower-impact swaps, and recommends a disposal category. Demo Simulation Mode provides the same analytics without camera access.

## What problem it addresses

People often cannot easily compare the environmental impact of everyday items or know how to sort them. EcoLens turns a camera view into simple, actionable prompts and illustrates how small daily savings could add up across a community.

All item footprints and recovery values are illustrative estimates, not product-specific measurements. Disposal rules differ by location; check local guidance.

## Tech stack

- Python and Streamlit for the interactive app
- Ultralytics YOLO-World (`yolov8s-worldv2.pt`) for open-vocabulary detection of supported everyday items
- OpenCV for webcam capture
- Pandas for the community forecast chart

## Run on Windows

Open PowerShell or Command Prompt in the project folder and run:

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

The first webcam run may download `yolov8s-worldv2.pt`. The app enlarges the camera panel and reports the resolution provided by the webcam driver; it uses 960px inference for more detail. Allow camera access when prompted. If no webcam is available, enable **Demo Simulation Mode** and choose sample items in the sidebar.

## Modes

- **Footprint & Eco-Swap Mode** shows estimated lifecycle CO₂e and greener alternatives.
- **Smart Disposal & Recovery Mode** shows suggested bins and estimated savings from better choices or sorting.
- **Community Forecast Scale** projects one year of potential savings for 10–1,000 users based on the current item basket.

Open-vocabulary detection includes the listed items (such as laptops, pens, eyeglasses, clothing, furniture, and cables), but cannot reliably identify every object or guarantee recognition regardless of color, shape, lighting, or angle. Estimates are illustrative.

## Publish a shareable online app

The source code can be hosted in a public GitHub repository and deployed as a Streamlit Community Cloud app:

1. Create a **public** repository on GitHub.
2. Upload `app.py`, `eco_data.py`, `requirements.txt`, `README.md`, and `.gitignore` from this project. Do not upload `.venv` or model `.pt` files; the model downloads when needed.
3. In Streamlit Community Cloud, create an app from that repository, select its branch, and set the main file to `app.py`.
4. Deploy and share the app URL.

The online app opens in Demo Simulation Mode. A cloud server cannot access a visitor's local webcam through `cv2.VideoCapture(0)`; live webcam capture works when running locally on Windows. Browser-based webcam streaming would require an additional WebRTC integration.
>>>>>>> c1c6e1d (Add Ecolens-AI project files)
