from pydantic_settings import BaseSettings
import os

class Settings(BaseSettings):
    REDIS_URL: str = "redis://localhost:6379/0"
    MODEL_PATH: str = "models/Meta-Llama-3-8B-Instruct.Q4_K_M.gguf"
    OUTPUT_DIR: str = "output"
    TEMP_DIR: str = "temp"
    USE_NVENC: bool = True
    
    # Parâmetros de Vídeo
    CROP_WIDTH: int = 608   # 1080 * (9/16)
    CROP_HEIGHT: int = 1080
    
    class Config:
        env_file = ".env"

settings = Settings()

os.makedirs(settings.OUTPUT_DIR, exist_ok=True)
os.makedirs(settings.TEMP_DIR, exist_ok=True)