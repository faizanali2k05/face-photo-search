from fastapi import FastAPI, UploadFile, File, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
import shutil
import os
import uuid
import cv2
import numpy as np

from insightface.app import FaceAnalysis

from database import engine, SessionLocal, Base
from models import Photo, Face, Person

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Face Photo Search Local MVP")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
FACE_DIR = "face_crops"
EMBEDDING_DIR = "embeddings"
PEOPLE_DIR = "people"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(FACE_DIR, exist_ok=True)
os.makedirs(EMBEDDING_DIR, exist_ok=True)
os.makedirs(PEOPLE_DIR, exist_ok=True)

app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
app.mount("/face_crops", StaticFiles(directory=FACE_DIR), name="face_crops")
app.mount("/people", StaticFiles(directory=PEOPLE_DIR), name="people")

face_app = FaceAnalysis(name="buffalo_l")
face_app.prepare(ctx_id=-1, det_size=(640, 640))

SIMILARITY_THRESHOLD = 0.45


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def cosine_similarity(a, b):
    a = a / np.linalg.norm(a)
    b = b / np.linalg.norm(b)
    return float(np.dot(a, b))


def safe_folder_name(name):
    cleaned = "".join(c for c in name if c.isalnum() or c in (" ", "_", "-")).strip()
    return cleaned.replace(" ", "_") or f"person_{uuid.uuid4()}"


def get_person_average_embedding(person: Person):
    embeddings = []

    for face in person.faces:
        if face.embedding_path and os.path.exists(face.embedding_path):
            embeddings.append(np.load(face.embedding_path))

    if not embeddings:
        return None

    return np.mean(embeddings, axis=0)


def find_or_create_person(embedding, db: Session):
    persons = db.query(Person).all()

    best_person = None
    best_score = -1

    for person in persons:
        avg_embedding = get_person_average_embedding(person)

        if avg_embedding is None:
            continue

        score = cosine_similarity(embedding, avg_embedding)

        if score > best_score:
            best_score = score
            best_person = person

    if best_person and best_score >= SIMILARITY_THRESHOLD:
        return best_person

    person_number = db.query(Person).count() + 1
    folder_name = f"Person_{person_number}"

    person = Person(
        name=folder_name,
        folder_name=folder_name
    )

    db.add(person)
    db.commit()
    db.refresh(person)

    os.makedirs(os.path.join(PEOPLE_DIR, folder_name), exist_ok=True)

    return person


def copy_photo_to_person_folder(photo_path, person: Person):
    person_folder = os.path.join(PEOPLE_DIR, person.folder_name)
    os.makedirs(person_folder, exist_ok=True)

    filename = os.path.basename(photo_path)
    destination = os.path.join(person_folder, filename)

    if not os.path.exists(destination):
        shutil.copy(photo_path, destination)


def process_photo_faces(photo_id, image_path, db: Session):
    image = cv2.imread(image_path)

    if image is None:
        return []

    detected_faces = face_app.get(image)
    saved_faces = []

    for face in detected_faces:
        x1, y1, x2, y2 = face.bbox.astype(int)

        x1 = max(0, x1)
        y1 = max(0, y1)
        x2 = min(image.shape[1], x2)
        y2 = min(image.shape[0], y2)

        face_crop = image[y1:y2, x1:x2]

        if face_crop.size == 0:
            continue

        embedding = face.embedding.astype(np.float32)

        person = find_or_create_person(embedding, db)

        crop_filename = f"{uuid.uuid4()}.jpg"
        crop_path = os.path.join(FACE_DIR, crop_filename)
        cv2.imwrite(crop_path, face_crop)

        embedding_filename = f"{uuid.uuid4()}.npy"
        embedding_path = os.path.join(EMBEDDING_DIR, embedding_filename)
        np.save(embedding_path, embedding)

        db_face = Face(
            photo_id=photo_id,
            person_id=person.id,
            x=float(x1),
            y=float(y1),
            width=float(x2 - x1),
            height=float(y2 - y1),
            face_crop_path=crop_path,
            embedding_path=embedding_path,
        )

        db.add(db_face)
        db.commit()
        db.refresh(db_face)

        copy_photo_to_person_folder(image_path, person)

        saved_faces.append({
            "id": db_face.id,
            "person_id": person.id,
            "person_name": person.name,
            "face_url": f"http://127.0.0.1:8000/face_crops/{crop_filename}",
        })

    return saved_faces


@app.get("/")
def home():
    return {"message": "Backend running"}


@app.post("/upload-bulk")
def upload_bulk(files: list[UploadFile] = File(...), db: Session = Depends(get_db)):
    uploaded = []

    for file in files:
        extension = os.path.splitext(file.filename)[1].lower()

        if extension not in [".jpg", ".jpeg", ".png", ".webp"]:
            continue

        unique_filename = f"{uuid.uuid4()}{extension}"
        filepath = os.path.join(UPLOAD_DIR, unique_filename)

        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        photo = Photo(
            filename=file.filename,
            filepath=filepath
        )

        db.add(photo)
        db.commit()
        db.refresh(photo)

        faces = process_photo_faces(photo.id, filepath, db)

        uploaded.append({
            "id": photo.id,
            "filename": photo.filename,
            "url": f"http://127.0.0.1:8000/uploads/{unique_filename}",
            "face_count": len(faces),
            "faces": faces,
        })

    return {
        "uploaded_count": len(uploaded),
        "photos": uploaded
    }


@app.get("/photos")
def get_photos(db: Session = Depends(get_db)):
    photos = db.query(Photo).order_by(Photo.created_at.desc()).all()
    result = []

    for photo in photos:
        photo_filename = os.path.basename(photo.filepath)

        faces = []
        for face in photo.faces:
            crop_filename = os.path.basename(face.face_crop_path)

            faces.append({
                "id": face.id,
                "person_id": face.person_id,
                "person_name": face.person.name if face.person else None,
                "face_url": f"http://127.0.0.1:8000/face_crops/{crop_filename}",
            })

        result.append({
            "id": photo.id,
            "filename": photo.filename,
            "url": f"http://127.0.0.1:8000/uploads/{photo_filename}",
            "face_count": len(faces),
            "faces": faces,
        })

    return result


@app.get("/people")
def get_people(db: Session = Depends(get_db)):
    people = db.query(Person).order_by(Person.id.asc()).all()
    result = []

    for person in people:
        face_urls = []
        photo_urls = []

        for face in person.faces:
            if face.face_crop_path:
                crop_filename = os.path.basename(face.face_crop_path)
                face_urls.append(f"http://127.0.0.1:8000/face_crops/{crop_filename}")

            if face.photo and face.photo.filepath:
                photo_filename = os.path.basename(face.photo.filepath)
                url = f"http://127.0.0.1:8000/uploads/{photo_filename}"
                if url not in photo_urls:
                    photo_urls.append(url)

        result.append({
            "id": person.id,
            "name": person.name,
            "folder_name": person.folder_name,
            "face_count": len(person.faces),
            "face_urls": face_urls,
            "photo_urls": photo_urls,
        })

    return result


@app.api_route("/people/{person_id}/rename", methods=["PUT", "POST"])
def rename_person(person_id: int, data: dict, db: Session = Depends(get_db)):
    person = db.query(Person).filter(Person.id == person_id).first()

    if not person:
        return {"error": "Person not found"}

    new_name = data.get("name", "").strip()

    if not new_name:
        return {"error": "Name is required"}

    old_folder = os.path.join(PEOPLE_DIR, person.folder_name)
    new_folder_name = safe_folder_name(new_name)
    new_folder = os.path.join(PEOPLE_DIR, new_folder_name)

    if os.path.exists(old_folder) and not os.path.exists(new_folder):
        os.rename(old_folder, new_folder)
    else:
        os.makedirs(new_folder, exist_ok=True)

    person.name = new_name
    person.folder_name = new_folder_name

    db.commit()
    db.refresh(person)

    return {
        "id": person.id,
        "name": person.name,
        "folder_name": person.folder_name
    }