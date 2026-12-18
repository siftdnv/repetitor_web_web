from datetime import date, timedelta

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session

try:
    from app.database import get_db
    from app.models import lessons, student
except ImportError:
    from database import get_db
    from models import lessons, student


app = FastAPI()
templates = Jinja2Templates(directory='app/templates')

@app.get('/',response_class=HTMLResponse)
async def index( request: Request, db: Session = Depends(get_db)):
    today_lessons = db.query(lessons).filter(lessons.lesson_date == date.today()).order_by(lessons.lesson_time).all()
    pending_lessons = db.query(lessons).filter(lessons.payment_status == 'pending').all()
    paid_sum = db.query(func.sum(lessons.price_rub)).filter(lessons.payment_status == 'paid').scalar() or 0
    pending_sum = db.query(func.sum(lessons.price_rub)).filter(lessons.payment_status == 'pending').scalar() or 0
    completed_count = db.query(lessons).filter(lessons.status.in_(['completed','late_canceled'])).count()
    total_count = db.query(lessons).count()
    context = {
        "today_lessons": today_lessons,
        "pending_lessons": pending_lessons,
        "paid_sum": paid_sum,
        "pending_sum": pending_sum,
        "completed_count": completed_count,
        "total_count": total_count,
        "today": date.today(),
    }
    return templates.TemplateResponse(request=request, name='index.html',context = context)

@app.get('/schedule',response_class=HTMLResponse)
async def schedule(request: Request, db : Session = Depends(get_db)):
    all_students = db.query(student).all()
    monday = date.today() - timedelta(days=date.today().weekday())
    today = date.today()

    days = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]

    week_days = []

    for i in range(7):
        current_day = monday + timedelta(i)

        week_days.append({
            'name' : days[i],
            'date' : current_day,
            'is_today' : current_day == today,
            'lessons' : db.query(lessons).filter(lessons.lesson_date==current_day).order_by(lessons.lesson_time).all()
        })
    context = {
        'students' : all_students,
        'week_days' : week_days,
        'today' : today
    }
    return templates.TemplateResponse(request=request, name='schedule.html',context = context)

@app.get('/students',response_class=HTMLResponse)
async def students(request: Request, db : Session = Depends(get_db)):
    students_all = db.query(student).all()
    end_abonement = db.query(student).filter(student.lessons_left <= 2, student.payment_type == 'абонемент').all()
    context = {
        'students_all' : students_all,
        'end_abonement' : end_abonement
    }
    return templates.TemplateResponse(request=request, name='students.html',context = context)

@app.post('/lessons/{id_lesson}/status')
async def update_lesson_status(
    id_lesson : int,
    status : str = Form(...),
    db : Session = Depends(get_db)
):
    lesson = db.query(lessons).filter(lessons.id_lesson == id_lesson).first()

    if lesson:
        if lesson.status == 'planned' and status in ("completed", "late_canceled"):
            if lesson.student.payment_type == 'абонемент':
                if lesson.student.lessons_left > 0:
                    lesson.student.lessons_left -= 1
                    lesson.payment_status = 'paid'
                else:
                    lesson.payment_status = 'pending'
            else:
                lesson.payment_status = 'pending'
        elif status == 'canceled':
            lesson.payment_status = 'unpaid'

        lesson.status = status
        db.commit()
    return RedirectResponse(url="/", status_code=303)

@app.post('/lessons/{id_lesson}/paid')
async def update_lesson_payment(
    id_lesson : int,
    db : Session = Depends(get_db)
):
    lesson = db.query(lessons).filter(lessons.id_lesson == id_lesson).first()
    if lesson:
        lesson.payment_status = 'paid'
        db.commit()
    return RedirectResponse(url="/", status_code=303)

@app.post('/schedule')
async def schedule_create(
    id_student : int = Form(...),
    lesson_date : date = Form(...),
    lesson_time : str = Form(...),
    is_makeup : bool = Form(False),
    platform : str = Form('Zoom'),
    db : Session = Depends(get_db)
):
    st = db.query(student).filter(student.id_student == id_student).first()

    if st:
        new_lesson = lessons(
            id_student=st.id_student,
            subject=st.subject,
            lesson_date=lesson_date,
            lesson_time=lesson_time,
            price_rub=st.rate_rub,
            payment_type=st.payment_type,
            payment_status='paid' if st.payment_type == 'абонемент' else 'pending',
            is_makeup=is_makeup,
            status='planned',
            platform=platform
        )
        db.add(new_lesson)
        db.commit()
    return RedirectResponse(url="/schedule", status_code=303)



@app.post('/students')
async def student_create(
    full_name : str = Form(...),
    subject : str = Form(...),
    grade : int = Form(...),
    goal : str = Form(...),
    rate_rub : int = Form(...),
    payment_plan : str = Form(...),
    db : Session = Depends(get_db)
):
    if payment_plan == 'sub_8':
        payment_plan, left = 'абонемент', 8
    elif payment_plan == 'sub_4':
        payment_plan, left = 'абонемент', 4
    else:
        payment_plan, left = 'разовая', 0

    new_st = student(
        full_name = full_name,
        subject = subject,
        grade = grade,
        goal = goal,
        rate_rub = rate_rub,
        lessons_left = left,
        payment_type = payment_plan,

        platform='Zoom'
    )
    db.add(new_st)
    db.commit()
    return RedirectResponse(url="/students", status_code=303)

@app.post('/students/{id_student}/topup')
async def update_students(
    id_student : int,
    count : int = Form(...),
    db : Session = Depends(get_db)
):
    st = db.query(student).filter(student.id_student == id_student).first()

    if st:
        st.lessons_left += count

        db.commit()
    return RedirectResponse(url="/students", status_code=303)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8080)
