from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from app.worker import celery_app
import os

app = FastAPI()

# Configuração de CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Modelo de Dados (O contrato entre o Site e a API)
class VideoRequest(BaseModel):
    url: str
    model: str = "medium"
    strategy: str = "viral"
    subtitle_style: str = "karaoke"

# Rota Principal
@app.post("/process")
async def process_video(request: VideoRequest):
    # Envia a tarefa para o Celery com TODOS os argumentos
    task = celery_app.send_task(
        "app.worker.process_video_task",
        args=[request.url, request.model, request.strategy, request.subtitle_style]
    )
    return {"job_id": task.id}

# Rota de Status (Polling)
@app.get("/status/{job_id}")
async def get_status(job_id: str):
    task_result = celery_app.AsyncResult(job_id)
    response = {
        "status": task_result.status,
        "meta": task_result.info if task_result.status != 'SUCCESS' else None,
        "result": task_result.result if task_result.status == 'SUCCESS' else None
    }
    # Tratamento para evitar quebras se o meta for nulo
    if response["status"] == "PROGRESS" and not response["meta"]:
        response["meta"] = {"status": "Processando..."}
        
    return JSONResponse(response)

# Servir o Front-end
app.mount("/", StaticFiles(directory=".", html=True), name="static")