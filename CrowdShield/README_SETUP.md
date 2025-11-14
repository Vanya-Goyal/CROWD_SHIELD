# CrowdShield - Setup Guide

## Project Structure

```
thapar_hakathon/
└── crowdsafe/
    ├── crowd_app/              # Main Django app
    │   ├── models.py           # Database models (UserProfile, Event, Purchase, etc.)
    │   ├── views.py             # View functions
    │   ├── urls.py              # URL routing
    │   ├── admin.py             # Django admin configuration
    │   ├── signals.py           # Auto-create UserProfile on user creation
    │   └── management/
    │       └── commands/
    │           └── create_superadmin.py  # Command to create superadmin
    ├── templates/               # HTML templates
    │   ├── base.html            # Landing page
    │   ├── products_services.html
    │   └── dashboard.html
    ├── static/                  # Static files (CSS, JS, images, videos)
    └── crowdsafe/               # Django project settings
        ├── settings.py
        └── urls.py
```

## Database Models

### UserProfile
- Extends Django User with role information
- Roles: `superadmin`, `sub_superadmin`, `admin`, `regular`

### Event
- Events organized by Sub Superadmins
- Contains: event type, estimated crowd, number of admins

### Purchase
- Purchase records for users who buy services

### FormSubmission & EventFormSubmission
- Forms filled after purchase to promote users to Sub Superadmin

### AdminAssignment
- Links Sub Superadmins with their appointed Admins

## Setup Instructions

### 1. Create and Run Migrations

```bash
cd thapar_hakathon/crowdsafe
python manage.py makemigrations
python manage.py migrate
```

### 2. Create Superadmin

```bash
python manage.py create_superadmin --username superadmin --email admin@crowdshield.com --password your_password
```

Or without password (will generate one):
```bash
python manage.py create_superadmin
```

### 3. Run Development Server

```bash
python manage.py runserver
```

## User Flow

1. **Landing Page**: Users see signup modal first
2. **Signup**: User signs up → automatically shown login modal
3. **Login**: User logs in → redirected to landing page
4. **After Login**: "Try for Free" button changes to "Products & Services" link
5. **Purchase**: User purchases service → fills first form
6. **Event Form**: User fills second form (event type, crowd size, number of admins)
7. **Promotion**: User promoted to Sub Superadmin
8. **Admin Assignment**: Sub Superadmin can appoint Admins
9. **Dashboard Access**:
   - **Superadmin**: Can access ALL dashboards
   - **Sub Superadmin**: Can access their own and their admins' dashboards
   - **Admin**: Can access their assigned events (Streamlit AI model)
   - **Regular User**: Limited access

## API Endpoints

- `POST /api/signup/` - User signup
- `POST /api/login/` - User login
- `GET /products-services/` - Products and Services page (login required)
- `GET /dashboard/` - Dashboard (login required, role-based access)

## Next Steps

1. Add Products & Services page content (when HTML is provided)
2. Create purchase flow
3. Create form submission views
4. Integrate Streamlit AI model for Admins
5. Build dashboard views for each role

