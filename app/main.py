from fastapi import FastAPI, Request, Depends, HTTPException, Form, File, UploadFile
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.database import get_db
from app.models import Event, Venue, Attendance, User
from typing import Annotated
from datetime import date, time
import os
from pwdlib import PasswordHash
from starlette.middleware.sessions import SessionMiddleware
import csv

SESSION_SECRET_KEY = os.environ.get("SESSION_SECRET_KEY")

if not SESSION_SECRET_KEY:
    raise RuntimeError("Не задан SESSION_SECRET_KEY")

password_hash = PasswordHash.recommended()

app = FastAPI()

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET_KEY,
    max_age=60 * 60 * 24 * 7,
    same_site="lax",
    https_only=False
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

def get_current_user(request: Request, db: Session = Depends(get_db)) -> User | None:

    user_id = request.session.get("user_id")
    if user_id is None:
        return None
    return db.get(User, user_id)


@app.get("/register")
def register_page(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={"error": None}
    )


@app.post("/register")
def register(
    request: Request,
    username: Annotated[str, Form(min_length=3, max_length=50)],
    email: Annotated[str, Form(min_length=5, max_length=100)],
    password: Annotated[str, Form(min_length=8, max_length=128)],
    password_repeat: Annotated[str, Form(min_length=8, max_length=128)],
    db: Session = Depends(get_db)
):
    username = username.strip()
    email = email.strip().lower()

    if not username:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"error": "Введите имя пользователя"},
            status_code=400
        )

    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"error": "Введите корректную почту"},
            status_code=400
        )

    if password != password_repeat:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"error": "Пароли не совпадают"}
        )

    existing_user = db.scalar(select(User).where(User.username == username))

    if existing_user is not None:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"error": "Это имя пользователя уже занято"},
            status_code=400
        )

    existing_email = db.scalar(select(User).where(User.email == email))

    if existing_email is not None:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"error": "Эта почта уже зарегистрирована"},
            status_code=400
        )

    new_user = User(
        username=username,
        email=email,
        password_hash=password_hash.hash(password),
        role="user"
    )

    db.add(new_user)
    db.commit()

    request.session.clear()
    request.session["user_id"] = new_user.id

    return RedirectResponse("/", status_code=303)

@app.get("/login")
def login_page(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": None}
    )


@app.post("/login")
def login(
    request: Request,
    username: Annotated[str, Form()],
    password: Annotated[str, Form()],
    db: Session = Depends(get_db)
):
    username = username.strip()
    user = db.scalar(select(User).where(User.username == username))

    password_is_correct = False

    if user is not None and user.password_hash.startswith("$argon2"):
        password_is_correct = password_hash.verify(password, user.password_hash)

    if not password_is_correct:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"error": "Неверное имя пользователя или пароль"},
            status_code=400
        )

    request.session.clear()
    request.session["user_id"] = user.id

    return RedirectResponse("/", status_code=303)

@app.post("/logout")
def logout(request: Request):

    request.session.clear()

    return RedirectResponse("/", status_code=303)


@app.get("/")
def home(request: Request, db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user)):

    events = db.scalars(select(Event).order_by(Event.event_date, Event.event_time)).all()

    event_list = []

    for event in events:
        venue = db.get(Venue, event.venue_id)
        attendees_count = db.scalar(select(func.count(Attendance.id)).where(Attendance.event_id == event.id))

        event_list.append({
            "id": event.id,
            "title": event.title,
            "date": event.event_date.strftime("%d.%m.%Y"),
            "place": venue.name,
            "attendees_count": attendees_count
        })

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"events": event_list, "current_user": current_user, "imported_count": request.query_params.get("imported")}
    )


@app.get("/events/new")
def new_event_page(
    request: Request,
    current_user: User | None = Depends(get_current_user)
):
    if current_user is None:
        return RedirectResponse("/login", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="event_form.html",
        context={}
    )


@app.post("/events/new")
def create_event(
    
    title: Annotated[str, Form(min_length=3, max_length=150)],
    description: Annotated[str, Form(min_length=10)],
    event_date: Annotated[date, Form()],
    event_time: Annotated[time, Form()],
    venue_name: Annotated[str, Form(min_length=2, max_length=100)],
    venue_address: Annotated[str, Form(min_length=3, max_length=255)],
    telegram_url: Annotated[str | None, Form()] = None,

    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user)
):

    title = title.strip()
    description = description.strip()
    venue_name = venue_name.strip()
    venue_address = venue_address.strip()

    if not title or not description:
        raise HTTPException(status_code=422, detail="Название и описание обязательны")

    if not venue_name or not venue_address:
        raise HTTPException(422, "Заполните название места и адрес")

    if event_date < date.today():
        raise HTTPException(status_code=422, detail="Дата мероприятия не может быть в прошлом")

    if telegram_url:
        telegram_url = telegram_url.strip()

        if telegram_url and not telegram_url.startswith(("https://t.me/", "https://telegram.me/")):
            raise HTTPException(status_code=422, detail="Укажите корректную ссылку Telegram")


    new_venue = Venue(
        name=venue_name,
        address=venue_address
    )

    db.add(new_venue)
    db.flush()

    new_event = Event(
        title=title,
        description=description,
        event_date=event_date,
        event_time=event_time,
        creator_id=current_user.id,
        venue_id=new_venue.id,
        telegram_url=telegram_url or None
    )

    db.add(new_event)
    db.commit()

    return RedirectResponse(url="/", status_code=303)


@app.get("/events/{event_id}/edit")
def edit_event_page(
    request: Request,
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user)
):
    event = db.get(Event, event_id)

    if event is None:
        raise HTTPException(404, "Мероприятие не найдено")

    if current_user is None:
        return RedirectResponse("/login", status_code=303)

    if event.creator_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Вы не являетесь создателем этого мероприятия"
        )
    
    venue = db.get(Venue, event.venue_id)

    if venue is None:
        raise HTTPException(404, "Место проведения не найдено")

    event_data = {
        "id": event.id,
        "title": event.title,
        "description": event.description,
        "event_date": event.event_date.isoformat(),
        "event_time": event.event_time.strftime("%H:%M"),
        "venue_name": venue.name,
        "venue_address": venue.address,
        "telegram_url": event.telegram_url
    }

    return templates.TemplateResponse(
        request=request,
        name="event_edit.html",
        context={"event": event_data}
    )


@app.post("/events/{event_id}/edit")
def update_event(
    event_id: int,
    title: Annotated[str, Form(min_length=3, max_length=150)],
    description: Annotated[str, Form(min_length=10)],
    event_date: Annotated[date, Form()],
    event_time: Annotated[time, Form()],
    venue_name: Annotated[str, Form(min_length=2, max_length=100)],
    venue_address: Annotated[str, Form(min_length=3, max_length=255)],
    telegram_url: Annotated[str | None, Form()] = None,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user)
):
    event = db.get(Event, event_id)

    if event is None:
        raise HTTPException(404, "Мероприятие не найдено")

    if current_user is None:
        return RedirectResponse("/login", status_code=303)

    if event.creator_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Вы не являетесь создателем этого мероприятия"
        )

    venue = db.get(Venue, event.venue_id)

    if venue is None:
        raise HTTPException(404, "Место проведения не найдено")

    title = title.strip()
    description = description.strip()
    venue_name = venue_name.strip()
    venue_address = venue_address.strip()

    if not title or not description:
        raise HTTPException(422, "Заполните название и описание")

    if not venue_name or not venue_address:
        raise HTTPException(422, "Заполните название места и адрес")

    if telegram_url:
        telegram_url = telegram_url.strip()

        if telegram_url and not telegram_url.startswith(("https://t.me/", "https://telegram.me/")):
            raise HTTPException(422, "Укажите корректную ссылку Telegram")

    event.title = title
    event.description = description
    event.event_date = event_date
    event.event_time = event_time
    event.telegram_url = telegram_url or None
    venue.name = venue_name
    venue.address = venue_address

    db.commit()

    return RedirectResponse(url=f"/events/{event_id}",status_code=303)


@app.get("/events/{event_id}")
def event_detail(
    request: Request,
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user)
):

    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")

    venue = db.get(Venue, event.venue_id)

    attendance_records = db.scalars(select(Attendance).where(Attendance.event_id == event.id)).all()

    attendees = []
    is_attending = False
    for attendance in attendance_records:

        if current_user is not None:
            if attendance.user_id == current_user.id:
                is_attending = True

        user = db.get(User, attendance.user_id)
        if user is not None:
            attendees.append(user.username)

    event_data = {
        "id": event.id,
        "title": event.title,
        "date": event.event_date.strftime("%d.%m.%Y"),
        "time": event.event_time.strftime("%H:%M"),
        "place": venue.name,
        "address": venue.address,
        "description": event.description,
        "telegram": event.telegram_url,
        "attendees": attendees,
        "is_attending": is_attending,
        "creator_id": event.creator_id
    }

    return templates.TemplateResponse(request=request, name="event.html", context={"event": event_data, "current_user": current_user})


@app.post("/events/{event_id}/attend")
def attend_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user)
):

    if current_user is None:
        raise HTTPException(
            status_code=401,
            detail="Сначала войдите в аккаунт"
        )

    event = db.get(Event, event_id)

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="Мероприятие не найдено"
        )

    existing = db.scalar(select(Attendance).where(Attendance.user_id == current_user.id, Attendance.event_id == event_id))

    if existing is None:

        new_attendance = Attendance(
            user_id=current_user.id,
            event_id=event_id
        )

        db.add(new_attendance)
        db.commit()

    attendance_records = db.scalars(select(Attendance).where(Attendance.event_id == event_id)).all()

    attendees = []

    for attendance in attendance_records:
        user = db.get(User, attendance.user_id)

        if user is not None:
            attendees.append(user.username)

    return {"attendees": attendees,"count": len(attendees)}


@app.post("/events/{event_id}/cancel-attendance")
def cancel_attendance(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user)
):

    if current_user is None:
        raise HTTPException(401, "Сначала войдите в аккаунт")

    event = db.get(Event, event_id)

    if event is None:
        raise HTTPException(404, "Мероприятие не найдено")

    attendance = db.scalar(select(Attendance).where(Attendance.user_id == current_user.id,Attendance.event_id == event_id))

    if attendance is not None:
        db.delete(attendance)
        db.commit()

    attendance_records = db.scalars(select(Attendance).where(Attendance.event_id == event_id)).all()

    attendees = []

    for record in attendance_records:
        user = db.get(User, record.user_id)

        if user is not None:
            attendees.append(user.username)

    return {"attendees": attendees,"count": len(attendees)}

@app.post("/events/upload")
async def upload_events(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user)
):

    if current_user is None:
        return RedirectResponse("/login", status_code=303)

    if not file.filename.endswith(".csv"):
        raise HTTPException(400, "Нужен CSV-файл")

    content = await file.read()
    await file.close()

    if len(content) > 2_000_000:
        raise HTTPException(400, "Файл слишком большой")

    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(400, "Неверная кодировка файла")

    reader = csv.DictReader(text.splitlines())

    count = 0

    try:
        for row in reader:

            title = (row.get("title") or "").strip()
            description = (row.get("description") or "").strip()
            venue_name = (row.get("venue_name") or "").strip()
            venue_address = (row.get("venue_address") or "").strip()

            if not all([title, description, venue_name, venue_address]):
                raise ValueError("Заполните обязательные поля")

            if len(title) < 3 or len(title) > 150:
                raise ValueError("Неправильная длина названия")

            if len(description) < 10:
                raise ValueError("Описание слишком короткое")

            event_date = date.fromisoformat(row["event_date"])
            event_time = time.fromisoformat(row["event_time"])

            if event_date < date.today():
                raise ValueError("Дата мероприятия уже прошла")

            telegram_url = (row.get("telegram_url") or "").strip()

            if telegram_url and not telegram_url.startswith(
                ("https://t.me/", "https://telegram.me/")
            ):
                raise ValueError("Неправильная ссылка Telegram")

            venue = Venue(
                name=venue_name,
                address=venue_address
            )

            db.add(venue)
            db.flush()

            event = Event(
                title=title,
                description=description,
                event_date=event_date,
                event_time=event_time,
                creator_id=current_user.id,
                venue_id=venue.id,
                telegram_url=telegram_url or None
            )

            db.add(event)
            count += 1

        if count == 0:
            raise ValueError("В файле нет мероприятий")

        db.commit()

    except (ValueError, KeyError) as error:
        db.rollback()
        raise HTTPException(400, f"Ошибка в CSV: {error}")

    return RedirectResponse(
        url=f"/?imported={count}",
        status_code=303
    )