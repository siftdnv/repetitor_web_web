from sqlalchemy import Column, Integer, String, Boolean, Date, ForeignKey
from sqlalchemy.orm import relationship
try:
    from app.database import Base
except ImportError:
    from database import Base


class student(Base):
    __tablename__ = "students"

    id_student = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    grade = Column(Integer, nullable=False)
    goal = Column(String, nullable=False)
    rate_rub = Column(Integer, nullable=False)
    payment_type = Column(String, nullable=False)
    lessons_left = Column(Integer, default=0)
    platform = Column(String, default="Zoom")

    lessons = relationship("lessons", back_populates="student", cascade="all, delete-orphan")

class lessons(Base):
    __tablename__ = 'lessons'

    id_lesson = Column(Integer, primary_key=True, index=True)
    id_student = Column(Integer, ForeignKey('students.id_student'), nullable=False)
    subject = Column(String, nullable=False)
    lesson_date = Column(Date, nullable=False)
    lesson_time = Column(String, nullable=False)
    price_rub = Column(Integer, nullable=False)
    payment_type = Column(String, nullable=False)
    payment_status = Column(String, default="pending")
    is_makeup = Column(Boolean, default=False)
    status = Column(String, default="planned")
    homework_done = Column(Boolean, default=False)
    platform = Column(String, default="Zoom")

    student = relationship("student", back_populates="lessons")
