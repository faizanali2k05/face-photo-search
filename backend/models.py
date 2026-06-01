from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class Photo(Base):
    __tablename__ = "photos"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    filepath = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    faces = relationship("Face", back_populates="photo")


class Person(Base):
    __tablename__ = "persons"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=True)
    folder_name = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    faces = relationship("Face", back_populates="person")


class Face(Base):
    __tablename__ = "faces"

    id = Column(Integer, primary_key=True, index=True)

    photo_id = Column(Integer, ForeignKey("photos.id"))
    person_id = Column(Integer, ForeignKey("persons.id"), nullable=True)

    x = Column(Float)
    y = Column(Float)
    width = Column(Float)
    height = Column(Float)

    embedding_path = Column(String, nullable=True)
    face_crop_path = Column(String, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    photo = relationship("Photo", back_populates="faces")
    person = relationship("Person", back_populates="faces")