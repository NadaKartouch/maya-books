from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import books, chat

app = FastAPI(title="Maya Books API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in production
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(books.router, prefix="/books", tags=["books"])
app.include_router(chat.router,  prefix="/chat",  tags=["chat"])


@app.get("/health")
def health():
    return {"status": "ok"}
