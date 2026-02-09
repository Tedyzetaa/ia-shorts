import os
from celery import Celery
from app.config import settings
from app.core import downloader, transcriber, analyzer, vision, renderer

# Configuração do Celery
celery_app = Celery("worker", broker=settings.REDIS_URL, backend=settings.REDIS_URL)

@celery_app.task(bind=True)
def process_video_task(self, url: str, model_size: str, strategy: str, sub_style: str):
    job_id = self.request.id
    
    try:
        # --- 1. DOWNLOAD ---
        self.update_state(state='PROGRESS', meta={'status': 'Baixando vídeo (YouTube)...'})
        print(f"[{job_id}] Baixando: {url}")
        video_path = downloader.download_video(url, job_id)

        # --- 2. TRANSCRIÇÃO ---
        self.update_state(state='PROGRESS', meta={'status': f'Transcrevendo (Modelo: {model_size})...'})
        print(f"[{job_id}] Transcrevendo com {model_size}...")
        transcript_result = transcriber.transcribe_audio(video_path)

        # --- 3. ANÁLISE (LLAMA 3) ---
        self.update_state(state='PROGRESS', meta={'status': f'IA Analisando Conteúdo ({strategy})...'})
        print(f"[{job_id}] Llama 3 analisando com foco: {strategy}")
        
        analysis = analyzer.analyze_transcript(transcript_result, strategy)
        
        if not analysis:
            raise RuntimeError("IA não encontrou cortes interessantes.")
            
        print(f"[{job_id}] Corte escolhido: {analysis['reason']}")

        # Encontrar os timestamps exatos baseados no texto escolhido
        start_time, end_time = analyzer.find_timestamps(analysis, transcript_result['segments'])
        print(f"[{job_id}] Timestamps: {start_time} -> {end_time}")

        # --- 4. VISÃO COMPUTACIONAL (CROP VERTICAL) ---
        self.update_state(state='PROGRESS', meta={'status': 'Rastreando rosto (Active Speaker)...'})
        cam = vision.VirtualCamera()
        # Analisa o vídeo original para saber onde cortar (9:16)
        crop_data = cam.generate_crop_coordinates(video_path, start_time, end_time, width=9, height=16)

        # --- 5. RENDERIZAÇÃO FINAL ---
        self.update_state(state='PROGRESS', meta={'status': 'Renderizando e Legendando...'})
        
        output_filename = f"short_{job_id}.mp4"
        output_path = os.path.join(settings.OUTPUT_DIR, output_filename)
        
        # Gera o arquivo de legenda temporário (.ass)
        ass_path = os.path.join(settings.TEMP_DIR, f"{job_id}.ass")
        renderer.generate_karaoke_subtitles(transcript_result['segments'], start_time, end_time, ass_path, style=sub_style)
        
        # Renderiza o vídeo final (Corte + Crop + Legenda)
        renderer.render_video(video_path, output_path, start_time, end_time, crop_data, ass_path)
        
        # Limpeza
        if os.path.exists(video_path): os.remove(video_path)
        if os.path.exists(ass_path): os.remove(ass_path)
        
        print(f"[{job_id}] CONCLUÍDO: {output_path}")
        return {"status": "Concluído", "file": output_filename, "info": analysis}

    except Exception as e:
        error_msg = str(e)
        print(f"ERRO FATAL: {error_msg}")
        # Apenas lançamos o erro para o Celery tratar
        raise RuntimeError(error_msg)