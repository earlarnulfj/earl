# Windows Installation Guide

## Issue: psycopg2-binary Installation Error

If you're getting an error installing `psycopg2-binary` on Windows, here are solutions:

## Solution 1: Install Microsoft Visual C++ Build Tools (Recommended)

1. Download and install **Microsoft C++ Build Tools**:
   - Go to: https://visualstudio.microsoft.com/visual-cpp-build-tools/
   - Download "Build Tools for Visual Studio"
   - During installation, select "C++ build tools" workload
   - This will install the compiler needed to build psycopg2-binary

2. After installation, restart your terminal and try again:
   ```powershell
   pip install -r requirements.txt
   ```

## Solution 2: Use Pre-built Wheel (Easier)

Try installing psycopg2-binary separately first:

```powershell
pip install psycopg2-binary --upgrade
```

Then install the rest:
```powershell
pip install -r requirements.txt
```

## Solution 3: Skip psycopg2-binary for Local Development

If you're only developing locally and using SQLite (not PostgreSQL), you can temporarily skip psycopg2-binary:

1. Comment out psycopg2-binary in `requirements.txt`:
   ```
   # psycopg2-binary>=2.9.9,<3.0
   ```

2. Install other packages:
   ```powershell
   pip install -r requirements.txt
   ```

3. **Note**: You'll need psycopg2-binary when deploying to Render with PostgreSQL, but Render will handle the installation automatically during deployment.

## Solution 4: Use Python 3.11 or 3.12

If you're using Python 3.13, psycopg2-binary might not have pre-built wheels yet. Consider using Python 3.11 or 3.12 which have better wheel support:

1. Create a new virtual environment with Python 3.11 or 3.12
2. Install requirements again

## For Render Deployment

**Good news**: You don't need to worry about this for Render deployment! Render will automatically install psycopg2-binary during the build process on their Linux servers, which have all the necessary build tools.

The error only affects local Windows development. Your deployment will work fine.
