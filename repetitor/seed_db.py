from datetime import date, timedelta

try:
    from app.database import engine, SessionLocal, Base
    from app.models import student, lessons
except ImportError:
    from database import engine, SessionLocal, Base
    from models import student, lessons

Base.metadata.create_all(bind=engine)

db = SessionLocal()

try:
    if db.query(student).count() == 0:
        today = date.today()
        monday = today - timedelta(days=today.weekday())

        # --- Ученики ---
        students_data = [
            ("Алексей Смирнов",   "Математика",  11, "ЕГЭ",                2500, "абонемент", 5, "Zoom"),
            ("Мария Иванова",     "Физика",       9, "ОГЭ",                2000, "абонемент", 1, "Google Meet"),
            ("Дмитрий Козлов",    "Математика",   8, "Школьная программа", 2000, "разовая",   0, "Телемост"),
            ("Анна Волкова",      "Информатика", 11, "ЕГЭ",                2200, "абонемент", 8, "Discord"),
            ("Иван Петров",       "Физика",      11, "ЕГЭ",                2400, "абонемент", 6, "Zoom"),
            ("Ольга Сидорова",    "Русский язык", 9, "ОГЭ",                1800, "разовая",   0, "Google Meet"),
            ("Никита Морозов",    "Математика",  10, "ЕГЭ (профиль)",      2600, "абонемент", 4, "Zoom"),
            ("Екатерина Лебедева","Химия",       11, "ЕГЭ",                2300, "абонемент", 7, "Телемост"),
        ]
        students = [
            student(
                full_name=name, subject=subj, grade=grade, goal=goal,
                rate_rub=rate, payment_type=ptype,
                lessons_left=left, platform=plat,
            )
            for name, subj, grade, goal, rate, ptype, left, plat in students_data
        ]
        db.add_all(students)
        db.commit()

        # --- Уроки на текущую неделю ---
        # (id_student, день_недели 0=пн..6=вс, время, статус, payment_status, is_makeup, homework_done, platform)
        week_plan = [
            (0, 0, "16:00", "completed",      "paid",    False, True,  "Zoom"),
            (1, 0, "18:00", "planned",        "paid",    False, False, "Google Meet"),
            (3, 1, "17:00", "completed",      "paid",    False, True,  "Discord"),
            (6, 1, "19:00", "planned",        "pending", False, False, "Zoom"),
            (2, 2, "15:00", "completed",      "pending", False, True,  "Телемост"),
            (4, 2, "16:30", "planned",        "paid",    False, False, "Zoom"),
            (5, 3, "17:00", "canceled",       "unpaid",  False, False, "Google Meet"),
            (7, 3, "18:30", "planned",        "paid",    False, False, "Телемост"),
            (0, 4, "16:00", "planned",        "paid",    True,  False, "Zoom"),
            (1, 4, "18:00", "planned",        "paid",    False, False, "Google Meet"),
            (6, 5, "11:00", "planned",        "paid",    False, False, "Zoom"),
            (3, 5, "13:00", "planned",        "paid",    False, False, "Discord"),
        ]

        demo_lessons = []
        for idx, day_offset, time_str, status, pay_status, makeup, hw, plat in week_plan:
            st = students[idx]
            demo_lessons.append(lessons(
                id_student=st.id_student,
                subject=st.subject,
                lesson_date=monday + timedelta(days=day_offset),
                lesson_time=time_str,
                price_rub=st.rate_rub,
                payment_type=st.payment_type,
                payment_status=pay_status,
                is_makeup=makeup,
                status=status,
                homework_done=hw,
                platform=plat,
            ))

        # --- Пара уроков на прошлой неделе (для статистики) ---
        for idx, day_offset, time_str, status, pay_status in [
            (0, 0, "16:00", "completed", "paid"),
            (3, 2, "17:00", "completed", "paid"),
            (6, 4, "19:00", "completed", "paid"),
        ]:
            st = students[idx]
            demo_lessons.append(lessons(
                id_student=st.id_student,
                subject=st.subject,
                lesson_date=monday - timedelta(days=7 - day_offset),
                lesson_time=time_str,
                price_rub=st.rate_rub,
                payment_type=st.payment_type,
                payment_status=pay_status,
                is_makeup=False,
                status=status,
                homework_done=True,
                platform=st.platform,
            ))

        # --- Пара уроков на следующей неделе ---
        for idx, day_offset, time_str, status, pay_status in [
            (1, 1, "18:00", "planned", "pending"),
            (4, 3, "16:30", "planned", "paid"),
            (7, 5, "12:00", "planned", "paid"),
        ]:
            st = students[idx]
            demo_lessons.append(lessons(
                id_student=st.id_student,
                subject=st.subject,
                lesson_date=monday + timedelta(days=7 + day_offset),
                lesson_time=time_str,
                price_rub=st.rate_rub,
                payment_type=st.payment_type,
                payment_status=pay_status,
                is_makeup=False,
                status=status,
                homework_done=False,
                platform=st.platform,
            ))

        db.add_all(demo_lessons)
        db.commit()
        print(f"Засеяно: {len(students)} учеников, {len(demo_lessons)} уроков")
finally:
    db.close()
