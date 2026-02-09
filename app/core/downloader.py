import yt_dlp
import os
from app.config import settings

def download_video(url: str, job_id: str) -> str:
    """
    Downloader resiliente com retentativas automáticas para evitar erros de conexão.
    """
    output_template = os.path.join(settings.TEMP_DIR, f"{job_id}.%(ext)s")
    
    ydl_opts = {
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        'outtmpl': output_template,
        'quiet': False,
        'no_warnings': False,
        # --- Configurações de Resiliência de Rede ---
        'retries': 10,             # Tenta 10 vezes se a conexão cair
        'fragment_retries': 10,    # Tenta 10 vezes cada pedaço do vídeo
        'retry_sleep_functions': {'http': lambda n: 5}, # Espera 5s entre tentativas
        'continuedl': True,        # Tenta continuar de onde parou se cair
        'socket_timeout': 30,      # Tempo limite de 30s por pacote
        # --- Configurações Anti-Bloqueio ---
        'nocheckcertificate': True,
        'extractor_args': {
            'youtube': {
                'player_client': ['android', 'web'],
                'skip': ['dash', 'hls'], # Pula formatos que costumam dar erro de fragmento
            }
        },
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.37 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.37',
        }
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Extrai info e baixa
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            
            # Garante que o arquivo realmente existe no disco
            if not os.path.exists(filename):
                # Tenta procurar por extensões comuns se o nome exato falhar
                base_path = os.path.join(settings.TEMP_DIR, job_id)
                for ext in ['.mp4', '.mkv', '.webm']:
                    if os.path.exists(base_path + ext):
                        return base_path + ext
                raise FileNotFoundError("O download terminou mas o arquivo não foi encontrado.")
                
            return filename
    except Exception as e:
        print(f"ERRO DE REDE NO DOWNLOAD: {e}")
        # Retornamos uma string simples para não quebrar o Celery no Windows
        raise RuntimeError(f"Erro de conexão no YouTube: {str(e)}")