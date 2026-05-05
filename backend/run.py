"""便捷启动：python -m backend.run  或  python backend/run.py"""
import uvicorn
from backend.app.config import HOST, PORT

if __name__ == "__main__":
    uvicorn.run("backend.app.main:app", host=HOST, port=PORT, reload=False)
