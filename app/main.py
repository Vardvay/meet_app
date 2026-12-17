from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.database import get_db
from app.models import Event, Venue, Attendance, User

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

@app.get("/")
def home(request: Request, db: Session = Depends(get_db)):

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
        context={"events": event_list}
    )


@app.get("/events/{event_id}")
def event_detail(request: Request, event_id: int, db: Session = Depends(get_db)):

    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")

    venue = db.get(Venue, event.venue_id)

    attendance_records = db.scalars(select(Attendance).where(Attendance.event_id == event.id)).all()

    attendees = []
    for attendance in attendance_records:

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
        "attendees": attendees
    }

    return templates.TemplateResponse(request=request, name="event.html", context={"event": event_data})