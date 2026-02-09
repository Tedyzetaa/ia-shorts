from huggingface_hub import hf_hub_download
import os

# Configuração
REPO_ID = "QuantFactory/Meta-Llama-3-8B-Instruct-GGUF"
FILENAME = "Meta-Llama-3-8B-Instruct.Q4_K_M.gguf"
MODEL_DIR = "models"

# Cria a pasta se não existir
os.makedirs(MODEL_DIR, exist_ok=True)

print(f"Iniciando download de {FILENAME}...")
print("Isso pode demorar dependendo da sua internet (aprox. 5GB).")

try:
    path = hf_hub_download(
        repo_id=REPO_ID,
        filename=FILENAME,
        local_dir=MODEL_DIR,
        local_dir_use_symlinks=False
    )
    print(f"Sucesso! Modelo salvo em: {path}")
except Exception as e:
    print(f"Erro no download: {e}")