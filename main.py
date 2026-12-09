from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="MY BUSINESS GLOBAL",
    description="Plateforme mondiale de commerce et de services",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.get("/")
def accueil():
    return {
        "message": "Bienvenue sur MY BUSINESS GLOBAL !",
        "status": "En développement",
        "version": "1.0.0"
    }

@app.get("/api/v1/health")
def verification():
    return {
        "status": "OK",
        "application": "MY BUSINESS GLOBAL"
    }
