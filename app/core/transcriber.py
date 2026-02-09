import whisperx
import gc
import torch

def transcribe_audio(video_path: str):
    """
    Versão Estabilizada para evitar o travamento do Pyannote no Windows.
    """
    device = "cuda" if torch.cuda.is_available() else "cpu"
    compute_type = "int8" 

    print(f"--- [Transcriber] Modo de Estabilidade Ativo ---")

    # 1. Transcrição Direta
    print("--> Carregando Whisper (Medium)...")
    model = whisperx.load_model("medium", device, compute_type=compute_type)
    
    audio = whisperx.load_audio(video_path)
    print("--> Gerando texto do áudio...")
    result = model.transcribe(audio, batch_size=4)
    
    # Limpeza imediata
    del model
    gc.collect()
    torch.cuda.empty_cache()

    # 2. Alinhamento (Essencial para as legendas ficarem no tempo certo)
    print("--> Sincronizando palavras...")
    try:
        model_a, metadata = whisperx.load_align_model(language_code=result["language"], device=device)
        result = whisperx.align(result["segments"], model_a, metadata, audio, device, return_char_alignments=False)
        
        del model_a
        gc.collect()
        torch.cuda.empty_cache()
    except Exception as e:
        print(f"Aviso: Falha no alinhamento, usando tempo bruto. Erro: {e}")

    # REMOVEMOS A PARTE DA DIARIZAÇÃO (Pyannote) QUE CAUSA O TRAVAMENTO DE 9 HORAS.
    # O vídeo ainda será cortado e legendado perfeitamente sem isso.
    
    print("--- [Transcriber] Concluído com Sucesso ---")
    return result