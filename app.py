from pathlib import Path
from typing import List

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

app = FastAPI(title="FastAPI CRUD")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


# Pydantic-модели
class Item(BaseModel):
    id: int
    name: str = Field(min_length=1, max_length=100)
    price: float = Field(ge=0)
    description: str = ""


class ItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    price: float = Field(ge=0)
    description: str = ""


class User(BaseModel):
    id: int
    name: str
    email: str
    items: List[Item] = Field(default_factory=list)


# Учебные данные (хранятся в памяти до перезапуска приложения)
items: List[Item] = [
    Item(id=1, name="Ноутбук", price=65000, description="Учебный пример"),
    Item(id=2, name="Мышь", price=1500, description="Беспроводная мышь"),
]
next_item_id = 3

user = User(
    id=1,
    name="Алексей",
    email="alex@example.com",
    items=items
)


# Главная страница: передаём пользователя и его предметы в Jinja2
@app.get("/")
async def home(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "user": user, "items": user.items}
    )


# CREATE: добавить предмет через HTML-форму
@app.post("/items")
async def create_item_from_form(
    name: str = Form(...),
    price: float = Form(...),
    description: str = Form("")
):
    global next_item_id
    new_item = Item(
        id=next_item_id,
        name=name,
        price=price,
        description=description
    )
    user.items.append(new_item)
    next_item_id += 1
    return RedirectResponse(url="/", status_code=303)


# READ: получить весь список предметов в JSON
@app.get("/api/items", response_model=List[Item])
async def get_items():
    return user.items


# READ: получить один предмет
@app.get("/api/items/{item_id}", response_model=Item)
async def get_item(item_id: int):
    for item in user.items:
        if item.id == item_id:
            return item
    raise HTTPException(status_code=404, detail="Предмет не найден")


# CREATE: добавить предмет через JSON
@app.post("/api/items", response_model=Item, status_code=201)
async def create_item(item_data: ItemCreate):
    global next_item_id
    new_item = Item(id=next_item_id, **item_data.model_dump())
    user.items.append(new_item)
    next_item_id += 1
    return new_item


# UPDATE: изменить предмет
@app.put("/api/items/{item_id}", response_model=Item)
async def update_item(item_id: int, item_data: ItemCreate):
    for index, item in enumerate(user.items):
        if item.id == item_id:
            updated = Item(id=item_id, **item_data.model_dump())
            user.items[index] = updated
            return updated
    raise HTTPException(status_code=404, detail="Предмет не найден")


# DELETE: удалить предмет
@app.delete("/api/items/{item_id}")
async def delete_item(item_id: int):
    for index, item in enumerate(user.items):
        if item.id == item_id:
            user.items.pop(index)
            return {"message": "Предмет удалён"}
    raise HTTPException(status_code=404, detail="Предмет не найден")


# Удаление предмета с кнопки на странице
@app.post("/items/{item_id}/delete")
async def delete_item_from_page(item_id: int):
    for index, item in enumerate(user.items):
        if item.id == item_id:
            user.items.pop(index)
            break
    return RedirectResponse(url="/", status_code=303)


# Загрузка PNG/JPG-файла с сохранением в папку uploads
@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    allowed_extensions = {".png", ".jpg", ".jpeg"}
    extension = Path(file.filename or "").suffix.lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Разрешены только файлы PNG и JPG"
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Файл пустой")

    safe_name = Path(file.filename).name
    destination = UPLOAD_DIR / safe_name
    destination.write_bytes(content)

    return RedirectResponse(url="/", status_code=303)
