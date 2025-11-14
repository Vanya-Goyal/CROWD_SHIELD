"""
Streamlit app for crowd counting - integrates with Django backend
Run with: streamlit run streamlit_app.py
"""
import os
import time
import tempfile
import threading
from collections import deque
from typing import List, Tuple

import cv2
import numpy as np
import torch
import torch.nn as nn
import torchvision.transforms as T
import streamlit as st
from PIL import Image
import requests
import json
from twilio.rest import Client

# Twilio/email imports left as-is — used only if user enables alerts
try:
    from twilio.rest import Client
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
except ImportError:
    pass

# Django backend URL - update this to match your Django server
account_sid = os.getenv("TWILIO_ACCOUNT_SID")
DJANGO_BACKEND_URL = os.getenv('DJANGO_BACKEND_URL', 'http://localhost:8000')
auth_token = os.getenv("TWILIO_AUTH_TOKEN")
from_number='+16084655618'
client = Client(account_sid, auth_token)
# ---------- CONFIG / UI ----------
st.set_page_config(layout="wide", page_title="Adaptive Crowd Counting (YOLO + CSRNet)")
st.title("🛰 Adaptive Crowd Counting — YOLOv8 ↔ CSRNet")
st.write("Automatic switching between YOLO (fast) and CSRNet (dense) with SMS / Email alerts.")

col1, col2 = st.columns([2, 1])

with col2:
    st.subheader("Alert & Models")
    threshold_ui = st.slider("Alert Threshold (people)", 10, 2000, 150, step=5)
    enable_sms = st.checkbox("Enable Twilio SMS Alerts", value=False)
    enable_email = st.checkbox("Enable Email Alerts", value=False)

    st.markdown("Twilio (fill if using SMS)")
    
    twilio_to = st.text_input("To (recipient number)", value="", key="tw_to")

    st.markdown("Email (fill if using Email)")
    st.info("Tip: store credentials in Streamlit secrets or environment variables instead of typing them here.")
    email_user = st.text_input("Email Username", value="", key="email_user")
    email_pass = st.text_input("Email Password", value="", type="password", key="email_pass")
    email_to = st.text_input("Recipient Email", value="", key="email_to")

    st.markdown("---")
    st.markdown("CSRNet model file")
    st.write("Place csrnet.pth in this folder, or upload below (weights from trained CSRNet).")
    csrnet_local_found = os.path.exists("csrnet.pth")
    st.write(f"Local csrnet.pth found: {csrnet_local_found}")
    csrnet_upload = st.file_uploader("Upload csrnet.pth (optional)", type=["pth", "pt"], key="csr_upload")
    
    # Event ID input for Django integration - get from URL params if available
    url_event_id = ""
    try:
        # Use newer Streamlit API (v1.28+) - st.query_params
        # st.query_params is a dict-like object that supports .get() method
        if hasattr(st, 'query_params'):
            try:
                # Access query params - returns dict-like object
                params = st.query_params
                if params and "event_id" in params:
                    url_event_id = params.get("event_id", "")
                    # If it's a list (multiple values), take first one
                    if isinstance(url_event_id, list):
                        url_event_id = url_event_id[0] if url_event_id else ""
            except Exception as e:
                # Fallback to experimental API if newer one fails
                try:
                    if hasattr(st, 'experimental_get_query_params'):
                        query_params = st.experimental_get_query_params()
                        if query_params and "event_id" in query_params:
                            event_id_list = query_params.get("event_id", [])
                            url_event_id = event_id_list[0] if event_id_list else ""
                except:
                    pass
    except Exception:
        # Fallback - don't break if query params fail
        url_event_id = ""
    
    # Display event_id input
    if url_event_id:
        event_id = st.text_input("Event ID (from Django)", value=str(url_event_id), key="event_id", help="Event ID from URL - analytics will be saved automatically", disabled=True)
        st.success(f"✅ Event ID {url_event_id} loaded from URL. Analytics will be saved automatically.")
    else:
        event_id = st.text_input("Event ID (from Django)", value="", key="event_id", help="Enter the event ID to save analytics")
        if not event_id:
            st.warning("⚠️ No Event ID provided. Analytics will not be saved. Enter Event ID or access via dashboard.")

# ---------- Left column: Video & controls ----------
with col1:
    mode = st.radio("Input Mode", ["🎥 Live Camera", "📁 Upload Video"])
    st.markdown("Model status")
    model_status_box = st.empty()
    stframe = st.empty()

# ---------- Helpers: Alerts (non-blocking + cooldown) ----------
ALERT_COOLDOWN = 60  # seconds between alerts to avoid spam

def send_twilio_alert(count: int):
    if not (twilio_sid and twilio_auth and twilio_from and twilio_to):
        st.warning("Twilio credentials not complete; skipping SMS.")
        return
    try:
        client = Client(twilio_sid, twilio_auth)
        msg = client.messages.create(
  from_=from_number,
  body=f"⚠ ALERT: High Crowd Density Detected — Count: {int(count)}",
  twilio_to ='+918221944893'
)
        st.info(f"SMS sent: {getattr(msg, 'sid', 'unknown')}")
    except Exception as e:
        st.error(f"Twilio Error: {e}")

def send_email_alert(count: int):
    if not (email_user and email_pass and email_to):
        st.warning("Email credentials not complete; skipping email.")
        return
    try:
        msg = MIMEMultipart()
        msg["From"] = email_user
        msg["To"] = email_to
        msg["Subject"] = "⚠ High Crowd Density Alert"
        body = f"A high crowd density has been detected.\n\nCurrent Count: {int(count)}"
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(email_user, email_pass)
            server.send_message(msg)
        st.info("Email sent.")
    except Exception as e:
        st.error(f"Email Error: {e}")

def maybe_alert(count: int):
    """Start a background thread to send alerts, but throttle using session_state['last_alert_time']"""
    now = time.time()
    last = st.session_state.get("last_alert_time", 0)
    if now - last < ALERT_COOLDOWN:
        return
    st.session_state["last_alert_time"] = now

    def _send():
        if enable_sms:
            send_twilio_alert(count)
        if enable_email:
            send_email_alert(count)
    t = threading.Thread(target=_send, daemon=True)
    t.start()

def save_analytics_to_django(event_id: str, count: int, density_map: np.ndarray, model_used: str):
    """Save analytics data to Django backend"""
    if not event_id:
        return
    
    try:
        # Convert density map to JSON-serializable format
        density_data = None
        if density_map is not None:
            density_data = density_map.tolist()
        
        payload = {
            'event_id': event_id,
            'crowd_count': int(count),
            'density_map_data': density_data,
            'model_used': model_used
        }
        
        response = requests.post(
            f"{DJANGO_BACKEND_URL}/api/save-analytics/",
            json=payload,
            headers={'Content-Type': 'application/json'},
            timeout=5
        )
        
        if response.status_code == 200:
            st.session_state['last_save_time'] = time.time()
        else:
            st.warning(f"Failed to save analytics: {response.status_code}")
    except Exception as e:
        # Silently fail - don't interrupt the video stream
        pass

# ---------- CSRNet definition (simple) ----------
class CSRNet(nn.Module):
    def __init__(self):
        super(CSRNet, self).__init__()
        # frontend (VGG-like)
        self.frontend_feat = nn.Sequential(
            nn.Conv2d(3, 64, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(64, 64, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, stride=2),
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(128, 128, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, stride=2),
            nn.Conv2d(128, 256, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(256, 256, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(256, 256, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, stride=2),
            nn.Conv2d(256, 512, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(512, 512, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(512, 512, kernel_size=3, padding=1),
            nn.ReLU(inplace=True)
        )
        # backend (dilated convs)
        self.backend_feat = nn.Sequential(
            nn.Conv2d(512, 512, kernel_size=3, padding=2, dilation=2),
            nn.ReLU(inplace=True),
            nn.Conv2d(512, 512, kernel_size=3, padding=2, dilation=2),
            nn.ReLU(inplace=True),
            nn.Conv2d(512, 512, kernel_size=3, padding=2, dilation=2),
            nn.ReLU(inplace=True),
            nn.Conv2d(512, 256, kernel_size=3, padding=2, dilation=2),
            nn.ReLU(inplace=True),
            nn.Conv2d(256, 128, kernel_size=3, padding=2, dilation=2),
            nn.ReLU(inplace=True),
            nn.Conv2d(128, 64, kernel_size=3, padding=2, dilation=2),
            nn.ReLU(inplace=True)
        )
        self.output_layer = nn.Conv2d(64, 1, kernel_size=1)

    def forward(self, x):
        x = self.frontend_feat(x)
        x = self.backend_feat(x)
        x = self.output_layer(x)
        return x

# ---------- Model loaders (cached) ----------
@st.cache_resource
def load_yolo():
    try:
        from ultralytics import YOLO
    except Exception as e:
        st.error("Please install ultralytics: pip install ultralytics")
        raise e
    model = YOLO("yolov8n.pt")
    return model

@st.cache_resource
def load_csrnet(weights_path=None, device="cpu"):
    model = CSRNet().to(device)
    if weights_path and os.path.exists(weights_path):
        try:
            state = torch.load(weights_path, map_location=device)
            if isinstance(state, dict) and "state_dict" in state:
                state = state["state_dict"]
            model.load_state_dict(state, strict=False)
        except Exception as e:
            st.warning(f"CSRNet weight load warning: {e}")
    model.eval()
    return model

# ---------- Attempt to load models ----------
device = "cuda" if torch.cuda.is_available() else "cpu"
yolo_model = None
csr_model = None

try:
    model_status_box.info("Loading YOLOv8 model (this may download weights)...")
    yolo_model = load_yolo()
    model_status_box.success("YOLOv8 loaded.")
except Exception as e:
    model_status_box.error(f"YOLO load error: {e}")

# Handle CSRNet weights
csr_weights_path = "csrnet.pth"
if csrnet_upload is not None:
    with open(csr_weights_path, "wb") as f:
        f.write(csrnet_upload.read())
    st.success("Uploaded csrnet.pth saved.")

if os.path.exists(csr_weights_path):
    try:
        model_status_box.info("Loading CSRNet weights...")
        csr_model = load_csrnet(csr_weights_path, device=device)
        model_status_box.success("CSRNet loaded from csrnet.pth")
    except Exception as e:
        model_status_box.error(f"CSRNet load failed: {e}")
        csr_model = None
else:
    model_status_box.warning("CSRNet weights not found. Upload csrnet.pth to enable CSRNet.")

# ---------- Image preprocessing helpers ----------
transform_csr = T.Compose([
    T.ToPILImage(),
    T.Resize((512, 512)),
    T.ToTensor(),
    T.Normalize(mean=[0.485,0.456,0.406], std=[0.229,0.224,0.225])
])

def preprocess_for_csr(frame: np.ndarray):
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    img = transform_csr(rgb).unsqueeze(0)
    return img

def density_to_heatmap(density: np.ndarray, target_shape: Tuple[int,int]):
    h, w = target_shape[0], target_shape[1]
    dm = cv2.resize(density, (w, h))
    norm = dm - dm.min()
    if dm.max() > 0:
        norm = (norm / (dm.max())) * 255.0
    heat = cv2.applyColorMap(norm.astype(np.uint8), cv2.COLORMAP_JET)
    return heat

# ---------- Adaptive switching state ----------
N_SMOOTH = 8
count_history = deque(maxlen=N_SMOOTH)
bbox_area_history = deque(maxlen=N_SMOOTH)

def decide_model(yolo_count: int, avg_bbox_area: float):
    count_history.append(yolo_count)
    bbox_area_history.append(avg_bbox_area)

    median_count = float(np.median(list(count_history))) if len(count_history) > 0 else yolo_count
    median_area = float(np.median(list(bbox_area_history))) if len(bbox_area_history) > 0 else avg_bbox_area

    area_thresh = max(0.0008, median_area * 0.6)
    count_thresh = max(60, median_count * 1.5)

    if (avg_bbox_area > 0 and avg_bbox_area < area_thresh) or (yolo_count >= count_thresh):
        return "CSRNet"
    else:
        return "YOLO"

# ---------- Frame processing ----------
def run_yolo_on_frame(frame: np.ndarray, yolo_model):
    try:
        results = yolo_model.predict(source=frame, conf=0.35, imgsz=640, device=device, verbose=False)
    except Exception:
        results = yolo_model(frame, imgsz=640, conf=0.35)

    res = results[0]
    boxes = getattr(res, "boxes", None)
    persons = []
    h, w = frame.shape[:2]

    if boxes is not None:
        xyxy_all = getattr(boxes, "xyxy", None)
        cls_all = getattr(boxes, "cls", None)
        conf_all = getattr(boxes, "conf", None)

        if xyxy_all is not None:
            xyxy_np = np.asarray(xyxy_all.cpu()) if hasattr(xyxy_all, "cpu") else np.asarray(xyxy_all)
            cls_np = np.asarray(cls_all.cpu()) if cls_all is not None and hasattr(cls_all, "cpu") else (np.asarray(cls_all) if cls_all is not None else None)
            conf_np = np.asarray(conf_all.cpu()) if conf_all is not None and hasattr(conf_all, "cpu") else (np.asarray(conf_all) if conf_all is not None else None)

            for i, box in enumerate(xyxy_np):
                cls_i = int(cls_np[i]) if cls_np is not None else None
                if cls_i == 0:
                    x1, y1, x2, y2 = box.astype(int)
                    conf = float(conf_np[i]) if conf_np is not None else 0.0
                    persons.append(((x1,y1,x2,y2), conf))

    annotated = frame.copy()
    areas = []
    for (xyxy, conf) in persons:
        x1,y1,x2,y2 = xyxy
        cv2.rectangle(annotated, (x1,y1),(x2,y2),(0,255,0),2)
        cv2.putText(annotated, f"P:{conf:.2f}", (x1, max(y1-6,10)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255),1)
        areas.append((x2-x1)*(y2-y1) / (w*h + 1e-9))

    avg_area = float(np.mean(areas)) if areas else 0.0
    count = len(persons)
    return annotated, count, avg_area, persons

def run_csr_on_frame(frame: np.ndarray, csr_model):
    img_t = preprocess_for_csr(frame).to(device)
    with torch.no_grad():
        out = csr_model(img_t)
    density = out.squeeze().cpu().numpy()
    count = float(density.sum())
    heat = density_to_heatmap(density, (frame.shape[0], frame.shape[1]))
    overlay = cv2.addWeighted(frame, 0.6, heat, 0.4, 0)
    cv2.putText(overlay, f"CSRNet Count: {int(count)}", (30, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255,255,255), 3)
    return overlay, count, density

# ---------- Main loop: Video handling ----------
def process_stream(cap: cv2.VideoCapture):
    fps_time = time.time()
    use_csr_last = False
    last_save_time = 0
    SAVE_INTERVAL = 10  # Save analytics every 10 seconds

    while cap.isOpened() and st.session_state.get("running", True):
        ret, frame = cap.read()
        if not ret:
            break

        if yolo_model is None:
            stframe.image(frame, channels="BGR")
            st.warning("YOLO not loaded.")
            break

        annotated_yolo, yolo_count, avg_bbox_area, persons = run_yolo_on_frame(frame, yolo_model)

        if csr_model is not None:
            chosen = decide_model(yolo_count, avg_bbox_area)
        else:
            chosen = "YOLO"

        display_frame = annotated_yolo
        final_count = yolo_count
        density_map = None

        if chosen == "CSRNet" and csr_model is not None:
            try:
                csr_frame, csr_count, density_map = run_csr_on_frame(frame, csr_model)
                display_frame = csr_frame
                final_count = csr_count
                use_csr_last = True
            except Exception as e:
                display_frame = annotated_yolo
                final_count = yolo_count
                use_csr_last = False
                st.warning(f"CSRNet inference failed: {e}")
        else:
            use_csr_last = False
            cv2.putText(display_frame, f"YOLO Count: {int(yolo_count)}", (30, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255,255,255), 3)

        model_used_text = "CSRNet" if use_csr_last else "YOLOv8"
        cv2.putText(display_frame, f"Model: {model_used_text}", (30, 110),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0,255,255), 2)

        if final_count > threshold_ui:
            cv2.putText(display_frame, f"⚠ ALERT! Count: {int(final_count)}", (30, 160),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0,0,255), 3)
            maybe_alert(final_count)

        now = time.time()
        fps = 1.0 / (now - fps_time + 1e-9)
        fps_time = now
        cv2.putText(display_frame, f"FPS: {int(fps)}", (30, 210),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,0), 2)

        stframe.image(display_frame, channels="BGR")
        
        # Save analytics to Django backend periodically
        if event_id and (now - last_save_time) > SAVE_INTERVAL:
            save_analytics_to_django(event_id, final_count, density_map, model_used_text)
            last_save_time = now

    cap.release()
    st.info("Stream ended / stopped.")

# ---------- UI: Live / Upload with proper start/stop handling ----------
if "running" not in st.session_state:
    st.session_state["running"] = False
if "last_alert_time" not in st.session_state:
    st.session_state["last_alert_time"] = 0.0

if mode == "📁 Upload Video":
    video_file = st.file_uploader("Upload a crowd video (mp4 / avi / mov)", type=["mp4","avi","mov"])
    if video_file:
        tfile = tempfile.NamedTemporaryFile(delete=False)
        tfile.write(video_file.read())
        cap = cv2.VideoCapture(tfile.name)
        st.info("Processing uploaded video...")
        st.session_state["running"] = True
        process_stream(cap)
        st.session_state["running"] = False
        st.success("✅ Video processing completed.")
else:  # Live Camera
    if st.button("Start Live Camera"):
        st.session_state["running"] = True
    if st.button("Stop Live"):
        st.session_state["running"] = False

    if st.session_state["running"]:
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            st.error("Unable to open camera. Check camera permissions and device index.")
            st.session_state["running"] = False
        else:
            st.info("Starting camera — press Stop Live to end")
            try:
                process_stream(cap)
            except Exception as e:
                st.error(f"Live camera error: {e}")
                st.session_state["running"] = False
    else:
        st.text("Press 'Start Live Camera' to begin.")

st.markdown("---")
st.markdown("Notes & Tips")
st.markdown("""
- CSRNet requires trained weights (csrnet.pth). Put them in the same folder or upload them above.  
- YOLOv8 (yolov8n.pt) will be auto-downloaded by ultralytics if missing.  
- The auto-switching heuristic uses moving medians of detections and average bbox area.  
- Use GPU (CUDA) if available for much faster performance.
- Enter Event ID to save analytics to Django backend.
""")

