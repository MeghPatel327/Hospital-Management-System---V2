# Hospital Management System (V2)

A comprehensive web application for managing hospital operations, built with **Flask** (Backend) and **Vue.js** (Frontend).

## Prerequisites
Before you start, ensure you have the following installed on your machine:
- **Python 3.x**
- **Node.js & npm**
- **Redis Server** (required for Celery background tasks like CSV exports and caching)

## How to Run the App

You will need to open **three separate terminal/PowerShell windows** to run all the components of the application concurrently.

### 1. Start the Backend (Flask API)
Open the first terminal, navigate to the root directory of the project, and start the backend:
```powershell
python -m backend.app
```
*The backend will automatically start at `http://127.0.0.1:5000`.*

### 2. Start the Frontend (Vue App)
Open the second terminal, navigate to the `hms-frontend` directory, and run the development server:
```powershell
cd hms-frontend
npm install
npm run serve
```
*The output will tell you which port it's running on, typically `http://localhost:8080/`.*

### 3. Start the Celery Worker (Background Tasks)
Open the third terminal in the root directory. To ensure background jobs (like CSV data exports) work properly, launch the Celery worker:

**On Windows:**
```powershell
celery -A backend.celery_worker.celery worker --pool=solo --loglevel=info
```

**On Linux/Mac:**
```bash
celery -A backend.celery_worker.celery worker --loglevel=info
```

### 4. Open the App in Your Browser
Once all services are up and running, simply open your browser and navigate to:
**http://127.0.0.1:8080/**

> **Important:** Always use `127.0.0.1` rather than `localhost` to access the frontend, as mixing `localhost` (frontend) with `127.0.0.1` (backend) can lead to session cookie and login errors ("Unauthorized" errors).
