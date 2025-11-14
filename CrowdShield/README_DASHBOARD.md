# Event Dashboard Setup Guide

This guide explains how to set up and use the new event dashboard with live stream, heatmap, and analytics.

## Features

1. **Event Dashboard** - Shows event details, live camera stream, heatmap, and hourly population density charts
2. **Subhead Dashboard** - Individual dashboards for subheads with the same features
3. **Super Admin Access** - Super admins can view all subhead dashboards
4. **Analytics Storage** - Crowd counting data is stored in the database for historical analysis

## Setup Instructions

### 1. Database Migration

Run the migration to create the `CrowdAnalytics` model:

```bash
cd thapar_hakathon/crowdsafe
python manage.py migrate
```

### 2. Streamlit Setup

The Streamlit app is located at `streamlit_app.py`. To run it:

```bash
# Install required packages
pip install streamlit opencv-python torch torchvision ultralytics pillow requests

# Run Streamlit app
streamlit run streamlit_app.py
```

The Streamlit app will run on `http://localhost:8501` by default.

### 3. Django Server

Make sure your Django server is running:

```bash
python manage.py runserver
```

### 4. Integration

1. After submitting the event details form, you'll be redirected to `/event-dashboard/`
2. The dashboard shows:
   - Event information from the form
   - Live camera stream (iframe to Streamlit app)
   - Heatmap visualization
   - Hourly population density chart
   - Subhead management section

3. To save analytics from Streamlit:
   - Enter the Event ID in the Streamlit app
   - The app will automatically save analytics every 10 seconds

## Workflow

### For Sub Superadmins:

1. Complete event registration form
2. Complete event details form
3. Redirected to event dashboard
4. Add subheads using "Manage Subheads" button
5. View live stream and analytics

### For Subheads:

1. Login using credentials provided by sub superadmin
2. Access their dashboard with live stream and analytics
3. View heatmap and hourly charts

### For Super Admins:

1. Login with super admin credentials
2. View all subheads in main dashboard
3. Click "View Dashboard" to access any subhead's dashboard

## API Endpoints

- `GET /api/analytics/?event_id=<id>` - Get analytics data for charts
- `POST /api/save-analytics/` - Save analytics from Streamlit (no auth required)

## Notes

- The Streamlit iframe in the dashboard points to `http://localhost:8501` by default
- Update the iframe src in `event_dashboard.html` and `subhead_dashboard.html` if using a different port
- The heatmap visualization is a placeholder - integrate with your preferred heatmap library
- Analytics are saved every 10 seconds when Streamlit is running with an Event ID

## Troubleshooting

1. **Streamlit not loading**: Make sure Streamlit is running on port 8501
2. **Analytics not saving**: Check that Event ID is entered in Streamlit app
3. **Charts not updating**: Verify the analytics API endpoint is accessible
4. **No data in charts**: Make sure Streamlit has been running and saving data

