from fastapi import FastAPI, Request, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

events = [
    {
        "id": 1,
        "title": "Вечер живой музыки",
        "date": "20 января 2027",
        "time": "19:00",
        "place": "Клуб Сцена",
        "address": "ул. Музыкальная, 10",
        "description": "Большой вечер живой музыки. Вас ждут выступления местных исполнителей, хорошая атмосфера и новые знакомства.",
        "telegram": None,
        "attendees": ["Алексей", "Мария", "Иван"]
    },
    {
        "id": 2,
        "title": "Большой рок-концерт",
        "date": "25 января 2027",
        "time": "20:00",
        "place": "Концертный зал",
        "address": "ул. Центральная, 5",
        "description": "Концерт рок-групп с живым звуком и интересной программой.",
        "telegram": None,
        "attendees": ["Дмитрий", "Анна", "Сергей", "Елена"]
    }
]


@app.get("/")
def home(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"events": events}
    )


@app.get("/events/{event_id}")
def event_detail(request: Request, event_id: int):

    event = None

    for item in events:
        if item["id"] == event_id:
            event = item
            break

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="Мероприятие не найдено"
        )

    return templates.TemplateResponse(
        request=request,
        name="event.html",
        context={"event": event}
    )