from llama_cpp import Llama
import json
import os
import difflib
import re

def clean_text_for_ai(segments):
    """Limpa o texto para a IA processar melhor."""
    full_text = " ".join([seg['text'] for seg in segments])
    return re.sub(r'\s+', ' ', full_text).strip()

def extract_json_robust(text):
    """
    PINÇA DIGITAL: Procura o primeiro objeto JSON válido dentro da resposta da IA,
    ignorando qualquer texto introdutório ou explicativo.
    """
    try:
        # Tenta encontrar algo que comece com { e termine com }
        # re.DOTALL permite que o ponto (.) pegue quebras de linha
        match = re.search(r'(\{.*\})', text, re.DOTALL)
        
        if match:
            json_candidate = match.group(1)
            return json.loads(json_candidate)
        else:
            # Se não achou { }, tenta limpar markdown de código (```json ... ```)
            text = re.sub(r'```json', '', text)
            text = re.sub(r'```', '', text)
            return json.loads(text.strip())
            
    except Exception as e:
        print(f"--- [Analyzer] Falha na extração JSON: {e}")
        return None

def analyze_transcript(transcript_result, strategy="viral"):
    """
    Cérebro: Llama 3 com extração blindada de dados.
    """
    model_path = "models/Meta-Llama-3-8B-Instruct.Q4_K_M.gguf"
    
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Modelo não encontrado em: {model_path}")

    full_text = clean_text_for_ai(transcript_result['segments'])
    if len(full_text) > 20000: full_text = full_text[:20000] + "..."

    # Personas
    personas = {
        "viral": "Editor de TikTok focado em retenção absurda e curiosidade.",
        "educational": "Professor com didática perfeita e síntese.",
        "funny": "Comediante procurando o melhor punchline."
    }
    role = personas.get(strategy, personas["viral"])

    # Prompt Reforçado Anti-Erro de JSON
    prompt = f"""<|start_header_id|>system<|end_header_id|>
    Atue como: {role}
    Tarefa: Encontrar UM trecho contínuo (30s a 60s) na transcrição.
    
    REGRA DE OURO PARA JSON:
    NUNCA use aspas duplas (") dentro do texto. Use aspas simples (') se necessário.
    Exemplo ERRADO: "reason": "Ele disse "olá""
    Exemplo CORRETO: "reason": "Ele disse 'olá'"
    
    FORMATO DE RESPOSTA (JSON CRU):
    {{
        "start_text": "texto exato das primeiras 5 palavras",
        "end_text": "texto exato das últimas 5 palavras",
        "reason": "explicação curta sem aspas duplas"
    }}
    <|eot_id|><|start_header_id|>user<|end_header_id|>
    TRANSCRICAO:
    {full_text}
    
    Responda APENAS o JSON. Sem introduções.
    <|eot_id|><|start_header_id|>assistant<|end_header_id|>"""

    print(f"--- [Llama 3] Analisando ({strategy})... ---")
    
    try:
        llm = Llama(model_path=model_path, n_ctx=8192, n_gpu_layers=-1, verbose=False)
        
        # Temperatura baixa (0.4) para ser mais "robô" e menos "poeta"
        output = llm(prompt, max_tokens=600, stop=["<|eot_id|>"], temperature=0.4)
        
        response_text = output['choices'][0]['text'].strip()
        print(f"--- [IA Respondeu] {response_text[:100]}...") # Log para debug
        
        # USA A PINÇA DIGITAL
        data = extract_json_robust(response_text)
        
        if not data or not data.get("start_text"):
            raise ValueError("IA não gerou JSON válido mesmo com a pinça.")
            
        return data

    except Exception as e:
        print(f"ERRO IA: {e}")
        return {
            "start_text": "FALLBACK_MODE",
            "end_text": "FALLBACK_MODE",
            "reason": "Erro fatal na inteligência. Corte padrão."
        }

def find_timestamps(analysis, segments):
    """
    Algoritmo de Busca Híbrida (Mantido da versão anterior por ser excelente).
    """
    if analysis.get("start_text") == "FALLBACK_MODE":
        print("--- [Analyzer] Ativando Fallback (0s-60s) ---")
        return segments[0]['start'], min(segments[0]['start'] + 60.0, segments[-1]['end'])

    target_start = analysis['start_text'].lower().strip()
    target_end = analysis['end_text'].lower().strip()
    
    # Limpeza para busca
    t_start_clean = re.sub(r'[^\w\s]', '', target_start)
    t_end_clean = re.sub(r'[^\w\s]', '', target_end)

    print(f"--- [Analyzer] Buscando: '{target_start[:30]}...' -> '{target_end[:30]}...'")

    best_start_idx = -1
    best_start_score = 0.0
    
    # Busca Início
    for i, seg in enumerate(segments):
        seg_clean = re.sub(r'[^\w\s]', '', seg['text'].lower())
        
        if t_start_clean in seg_clean and len(t_start_clean) > 5:
            best_start_score = 1.0
            best_start_idx = i
            break
            
        score = difflib.SequenceMatcher(None, target_start, seg['text'].lower()).ratio()
        if score > best_start_score and score > 0.45:
            best_start_score = score
            best_start_idx = i

    if best_start_idx == -1:
        print("--- [Analyzer] Início não encontrado. Usando começo do vídeo.")
        best_start_idx = 0

    # Busca Fim
    best_end_idx = best_start_idx
    best_end_score = 0.0
    limit_idx = min(len(segments), best_start_idx + 150) # Procura nos próximos ~2-3 min

    for i in range(best_start_idx, limit_idx):
        seg_clean = re.sub(r'[^\w\s]', '', segments[i]['text'].lower())
        
        if t_end_clean in seg_clean and len(t_end_clean) > 5:
            best_end_score = 1.0
            best_end_idx = i
            break
            
        score = difflib.SequenceMatcher(None, target_end, segments[i]['text'].lower()).ratio()
        if score > best_end_score and score > 0.45:
            best_end_score = score
            best_end_idx = i

    start_time = segments[best_start_idx]['start']
    end_time = segments[best_end_idx]['end']
    
    # Validações de Tempo
    duration = end_time - start_time
    if duration < 15:
        print("--- [Analyzer] Corte muito curto (<15s). Expandindo para 50s.")
        end_time = min(start_time + 50.0, segments[-1]['end'])
    elif duration > 80:
        print("--- [Analyzer] Corte muito longo (>80s). Ajustando para 60s.")
        end_time = start_time + 60.0

    print(f"--- [Analyzer] Tempo Definido: {start_time:.2f}s até {end_time:.2f}s")
    return start_time, end_time