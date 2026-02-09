import torch
import os
import sys

# Tenta importar Llama e Numpy para garantir compatibilidade
try:
    from llama_cpp import Llama
    HAS_LLAMA = True
except ImportError:
    HAS_LLAMA = False

try:
    import numpy
    NUMPY_VER = numpy.__version__
except ImportError:
    NUMPY_VER = "Não instalado"

print("\n" + "="*50)
print("       DIAGNÓSTICO FINAL (GPU & DEPENDÊNCIAS)")
print("="*50)

# 1. VERIFICAÇÃO DO NUMPY (Crítico para WhisperX)
print(f"\n[1] NUMPY:")
print(f"    Versão instalada: {NUMPY_VER}")
if NUMPY_VER.startswith("1") or (NUMPY_VER.startswith("2.0")):
    print("    STATUS: ✅ Compatível com WhisperX")
else:
    print("    STATUS: ⚠️  ALERTA: Versão muito nova (pode dar erro no Whisper)")

# 2. VERIFICAÇÃO DO WHISPER (TORCH)
print(f"\n[2] MÓDULO DE TRANSCRIÇÃO (PyTorch):")
try:
    ver = torch.__version__
    print(f"    Versão instalada: {ver}")
    if "cu121" in ver or torch.cuda.is_available():
        gpu_name = torch.cuda.get_device_name(0)
        print(f"    STATUS: ✅ SUCESSO! GPU Detectada: {gpu_name}")
    else:
        print(f"    STATUS: ❌ FALHA: Rodando em CPU.")
except Exception as e:
    print(f"    ERRO: {e}")

# 3. VERIFICAÇÃO DO LLAMA (GGUF)
print(f"\n[3] MÓDULO DE INTELIGÊNCIA (Llama 3):")
model_path = "models/Meta-Llama-3-8B-Instruct.Q4_K_M.gguf"

if not os.path.exists(model_path):
    print(f"    ⚠️  ALERTA: Modelo não encontrado em {model_path}")
elif not HAS_LLAMA:
    print("    ❌ ERRO: Biblioteca llama_cpp não encontrada.")
else:
    try:
        # Teste rápido de carga na VRAM
        llm = Llama(model_path=model_path, n_gpu_layers=-1, verbose=False)
        layers = llm.context_params.n_gpu_layers
        if layers > 0:
            print(f"    STATUS: ✅ SUCESSO! {layers} camadas na GPU.")
        else:
            print(f"    STATUS: ⚠️  NA CPU (n_gpu_layers=0).")
    except Exception as e:
        print(f"    STATUS: ❌ ERRO DE CARREGAMENTO: {e}")

print("\n" + "="*50 + "\n")