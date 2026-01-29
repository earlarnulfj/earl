# Deployment Guide for Render with Supabase PostgreSQL

This guide will help you deploy your Django Medical Clinic application to Render using Supabase PostgreSQL and Mailjet for email.

## Prerequisites

1. A GitHub account (or GitLab/Bitbucket)
2. A Render account (sign up at https://render.com)
3. A Supabase account (sign up at https://supabase.com)
4. A Mailjet account (sign up at https://www.mailjet.com/)

## Step 1: Get Supabase PostgreSQL Connection String

1. Go to https://supabase.com and sign in
2. Create a new project or select an existing one
3. Go to **Settings** → **Database**
4. Scroll down to **Connection string** section
5. Select **URI** tab
6. Copy the connection string (format: `postgresql://postgres:[PASSWORD]@[HOST]:[PORT]/postgres`)
7. **Important**: Replace `[PASSWORD]` with your actual database password

## Step 2: Get Mailjet API Credentials

1. Go to https://www.mailjet.com/ and sign in
2. Navigate to **Account Settings** → **API Keys**
3. Copy your **API Key** (this will be `MAIL_JET_API`)
4. Copy your **Secret Key** (this will be `MAIL_JET_SECRET_KEY`)
5. **Important**: Verify your sender email address in Mailjet (Settings → Sender addresses)

## Step 3: Push Your Code to GitHub

1. Initialize git repository (if not already done):
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   ```

2. Create a new repository on GitHub

3. Push your code:
   ```bash
   git remote add origin https://github.com/yourusername/your-repo-name.git
   git branch -M main
   git push -u origin main
   ```

## Step 4: Deploy on Render

1. Go to https://dashboard.render.com
2. Click **New +** → **Web Service**
3. Connect your GitHub account if not already connected
4. Select your repository
5. Configure the service:
   - **Name**: `medicalclinic` (or your preferred name)
   - **Environment**: `Python 3`
   - **Build Command**: `./build.sh` or `bash build.sh`
   - **Start Command**: `gunicorn medicalclinic.wsgi:application`
   - **Plan**: Choose Free or Starter plan

## Step 5: Set Environment Variables in Render

In the Render dashboard, go to your service → **Environment** tab and add:

```
SECRET_KEY=your-production-secret-key-here (generate a new one!)
DEBUG=False
ALLOWED_HOSTS=your-app-name.onrender.com
DATABASE_URL=postgresql://postgres:[PASSWORD]@[HOST]:[PORT]/postgres
EMAIL_HOST=in-v3.mailjet.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
MAIL_JET_API=your-mailjet-api-key
MAIL_JET_SECRET_KEY=your-mailjet-secret-key
DEFAULT_FROM_EMAIL=Medical Clinic <your-verified-email@yourdomain.com>
```

**Important Notes:**
- Replace `your-verified-email@yourdomain.com` with an email address you've verified in Mailjet
- The `DEFAULT_FROM_EMAIL` must be a verified sender in your Mailjet account

### Generate a New SECRET_KEY

Run this in Python:
```python
from django.core.management.utils import get_random_secret_key
print(get_random_secret_key())
```

## Step 6: Run Migrations

After deployment, you can run migrations via Render's shell:

1. Go to your service in Render dashboard
2. Click **Shell** tab
3. Run:
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

## Step 7: Verify Deployment

1. Visit your app URL: `https://your-app-name.onrender.com`
2. Test the application
3. Test email sending functionality
4. Check logs in Render dashboard if there are any issues

## Local Development with PostgreSQL and Mailjet

To test PostgreSQL and Mailjet locally before deploying:

1. Update your `.env` file:
   ```
   DATABASE_URL=postgresql://postgres:[PASSWORD]@[HOST]:[PORT]/postgres
   MAIL_JET_API=your-mailjet-api-key
   MAIL_JET_SECRET_KEY=your-mailjet-secret-key
   DEFAULT_FROM_EMAIL=Medical Clinic <your-verified-email@yourdomain.com>
   EMAIL_HOST=in-v3.mailjet.com
   EMAIL_PORT=587
   EMAIL_USE_TLS=True
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run migrations:
   ```bash
   python manage.py migrate
   ```

## Troubleshooting

### Database Connection Issues
- Verify your DATABASE_URL is correct
- Check if your Supabase database is accessible
- Ensure your IP is whitelisted in Supabase (if required)

### Static Files Not Loading
- Make sure `STATIC_ROOT` is set correctly
- Verify `collectstatic` runs during build
- Check WhiteNoise middleware is in MIDDLEWARE

### Email Not Working
- Verify `MAIL_JET_API` and `MAIL_JET_SECRET_KEY` are correct
- Check that your sender email is verified in Mailjet
- Ensure `DEFAULT_FROM_EMAIL` matches a verified sender address
- Check Mailjet dashboard for email delivery logs
- Verify SMTP settings: `in-v3.mailjet.com:587` with TLS enabled

## Additional Resources

- [Render Documentation](https://render.com/docs)
- [Supabase Documentation](https://supabase.com/docs)
- [Mailjet Documentation](https://dev.mailjet.com/)
- [Django Deployment Checklist](https://docs.djangoproject.com/en/stable/howto/deployment/checklist/)
