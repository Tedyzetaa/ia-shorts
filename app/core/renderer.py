import os
import subprocess
import math

def time_to_ass_format(seconds):
    """Converte segundos (float) para formato de tempo ASS (H:MM:SS.cs)."""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    cs = int((seconds % 1) * 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

def generate_karaoke_subtitles(segments, start_time, end_time, output_path, style="karaoke"):
    """
    Gera um arquivo de legenda .ass com efeitos baseados no estilo escolhido.
    """
    
    # --- CONFIGURAÇÃO DE ESTILOS ---
    # Karaoke (Hormozi): Fonte Impact, Amarelo com borda preta, destaque em Verde/Ciano
    style_karaoke = (
        "Style: Default,Impact,20,&H0000FFFF,&H000000FF,&H00000000,&H00000000,"
        "0,0,0,0,100,100,0,0,1,2,1,2,10,10,10,1"
    )
    
    # Classic: Arial, Branco com sombra preta
    style_classic = (
        "Style: Default,Arial,16,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,"
        "-1,0,0,0,100,100,0,0,1,2,2,2,10,10,10,1"
    )

    selected_style_header = style_karaoke if style == "karaoke" else style_classic
    
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 384
PlayResY: 512

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
{selected_style_header}

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(header)

        for seg in segments:
            # Pula segmentos fora do corte escolhido
            if seg['end'] < start_time or seg['start'] > end_time:
                continue

            # Ajusta o tempo para começar do zero no vídeo cortado
            seg_start = max(0, seg['start'] - start_time)
            seg_end = max(0, seg['end'] - start_time)
            
            # Se tiver palavras alinhadas (Word-Level)
            if 'words' in seg:
                line_text = ""
                for word in seg['words']:
                    w_text = word['word'].strip()
                    # Tempo relativo da palavra
                    w_start = word['start'] - seg['start']
                    w_end = word['end'] - seg['start']
                    duration_cs = int((w_end - w_start) * 100)
                    
                    if style == "karaoke":
                        # Efeito Karaokê (\k): O player pinta a palavra progressivamente
                        # Usamos \k para preenchimento ou \kf para highlight
                        line_text += f"{{\\k{duration_cs}}}{w_text} " 
                    else:
                        line_text += f"{w_text} "
                
                start_fmt = time_to_ass_format(seg_start)
                end_fmt = time_to_ass_format(seg_end)
                f.write(f"Dialogue: 0,{start_fmt},{end_fmt},Default,,0,0,0,,{line_text.strip()}\n")
            
            else:
                # Fallback se não tiver alinhamento de palavras (usa a frase toda)
                start_fmt = time_to_ass_format(seg_start)
                end_fmt = time_to_ass_format(seg_end)
                f.write(f"Dialogue: 0,{start_fmt},{end_fmt},Default,,0,0,0,,{seg['text'].strip()}\n")

def render_video(video_path, output_path, start_time, end_time, crop_data, ass_path):
    """
    Usa FFmpeg para:
    1. Cortar o vídeo (Trim)
    2. Aplicar Crop Vertical Dinâmico (Rastreamento de rosto)
    3. Queimar as legendas
    """
    duration = end_time - start_time
    
    # Prepara o filtro de crop dinâmico do FFmpeg
    # O crop_data['crop_coords'] tem a posição X para cada frame.
    # Vamos simplificar usando uma expressão aritmética aproximada ou um valor fixo se for complexo demais passar arrays gigantes pro FFmpeg via CLI.
    # Para estabilidade agora, vamos pegar a média do crop (Corte Fixo Centralizado no Rosto) para evitar travar o CMD com comando gigante.
    
    coords = crop_data['crop_coords']
    if coords:
        avg_x = int(sum(coords) / len(coords))
    else:
        avg_x = 0
        
    crop_w = crop_data['crop_width']
    crop_h = crop_data['video_height'] # Altura total
    
    # Comando FFmpeg Otimizado
    # -ss: Seek rápido
    # -vf: Filtros de vídeo (Crop + Legenda)
    # -c:a copy (Copia o áudio sem reprocessar para ser rápido, mas precisa reencodar se cortar... então aac)
    
    # Caminho da legenda precisa ter as barras invertidas escapadas no Windows
    ass_path_escaped = ass_path.replace("\\", "/").replace(":", "\\:")

    filter_complex = (
        f"crop={crop_w}:{crop_h}:{avg_x}:0,"  # Corta verticalmente onde o rosto está
        f"ass='{ass_path_escaped}'"           # Queima a legenda
    )

    cmd = [
        "ffmpeg", "-y",
        "-ss", str(start_time),
        "-t", str(duration),
        "-i", video_path,
        "-vf", filter_complex,
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k",
        output_path
    ]

    print(f"--- [Renderer] Iniciando Renderização (FFmpeg)...")
    # print("Comando:", " ".join(cmd)) # Debug se precisar
    
    subprocess.run(cmd, check=True)