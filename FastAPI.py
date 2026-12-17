from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import redis
from redis.exceptions import ConnectionError, RedisError

app = FastAPI(title="FastAPI + Redis")

# Подключение к Redis (без пароля, порт 6379)
redis_client = redis.Redis(
    host="localhost",
    port=6379,
    db=0,
    decode_responses=True
)

def check_redis_connection() -> str:
    """Проверка подключения к Redis"""
    try:
        if redis_client.ping():
            return "Redis подключён"
        return "Redis недоступен"
    except (ConnectionError, RedisError):
        return "Redis недоступен"

def increment_visits() -> int:
    """Увеличивает счётчик посещений (INCR)"""
    try:
        return redis_client.incr("visits")
    except (ConnectionError, RedisError):
        return -1

def get_visits() -> int:
    """Получает текущее значение счётчика"""
    try:
        value = redis_client.get("visits")
        return int(value) if value is not None else 0
    except (ConnectionError, RedisError):
        return 0

@app.get("/", response_class=HTMLResponse)
def home():
    visits = increment_visits()
    status = check_redis_connection()

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>FastAPI + Redis</title>
        <style>
            body {{ font-family: Arial, sans-serif; max-width: 600px; margin: 50px auto; padding: 20px; }}
            .status {{ padding: 15px; border-radius: 8px; margin: 20px 0; font-size: 18px; }}
            .ok {{ background: #d4edda; color: #155724; }}
            .error {{ background: #f8d7da; color: #721c24; }}
            .counter {{ font-size: 32px; font-weight: bold; color: #333; }}
        </style>
    </head>
    <body>
        <h1>FastAPI + Redis</h1>
        
        <div class="status {'ok' if 'подключён' in status else 'error'}">
            {status}
        </div>
        
        <p>Количество посещений:</p>
        <div class="counter">{visits if visits >= 0 else 'ошибка'}</div>
        
        <p><small>Обновите страницу — счётчик увеличится</small></p>
    </body>
    </html>
    """

@app.get("/status")
def redis_status():
    return {"status": check_redis_connection()}

@app.get("/visits")
def visits_count():
    return {"visits": get_visits()}
