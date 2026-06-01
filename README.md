# Face Photo Search

A full-stack application for searching faces in photos using face recognition.

## Setup & Running

### Prerequisites
- Python 3.8+ (for backend)
- Node.js & npm (for frontend)

### Running Backend and Frontend in Different Terminals

#### Terminal 1: Backend
```bash
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --reload
```
The backend will run on `http://localhost:8000`

#### Terminal 2: Frontend
```bash
cd frontend
npm install
npm run dev
```
The frontend will run on `http://localhost:5173`

### Project Structure
- **backend/** - FastAPI application with face recognition
- **frontend/** - React + Vite application
