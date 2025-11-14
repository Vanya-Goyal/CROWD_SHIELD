# Quick Start Guide - Streamlit App

## Installation

All required packages have been installed. If you need to reinstall them:

```bash
cd thapar_hakathon/crowdsafe
pip install -r requirements.txt
```

Or install individually:
```bash
pip install ultralytics torchvision streamlit opencv-python torch pillow numpy requests
```

## Running the Streamlit App

1. **Navigate to the project directory**:
   ```bash
   cd thapar_hakathon/crowdsafe
   ```

2. **Start Streamlit server**:
   ```bash
   streamlit run streamlit_app.py
   ```

3. **Access the app**:
   - The app will open automatically in your browser
   - Or go to: `http://localhost:8501`

## Using with Django Dashboard

1. **Start Django server** (in a separate terminal):
   ```bash
   python manage.py runserver
   ```

2. **Start Streamlit server** (in another terminal):
   ```bash
   streamlit run streamlit_app.py
   ```

3. **Access Dashboard**:
   - Login to Django dashboard
   - Event ID will be automatically passed to Streamlit
   - Video analysis will start automatically

## Troubleshooting

### ModuleNotFoundError

If you get `ModuleNotFoundError`:
```bash
pip install <missing_module>
```

Common missing modules:
- `ultralytics` → `pip install ultralytics`
- `torchvision` → `pip install torchvision`
- `streamlit` → `pip install streamlit`
- `opencv-python` → `pip install opencv-python`

### Streamlit Not Starting

1. Check if port 8501 is already in use
2. Try a different port: `streamlit run streamlit_app.py --server.port 8502`
3. Update iframe src in dashboard templates if using different port

### Video Not Loading

1. Check camera permissions
2. Verify camera index (default is 0)
3. Try uploading a video file instead

### Analytics Not Saving

1. Verify Event ID is provided (from URL or manual input)
2. Check Django server is running
3. Verify `/api/save-analytics/` endpoint is accessible
4. Check browser console for errors

## Next Steps

1. Run migrations: `python manage.py migrate`
2. Create superadmin: `python manage.py create_superadmin --username admin --password admin123`
3. Start Django server
4. Start Streamlit server
5. Login and test the dashboard

