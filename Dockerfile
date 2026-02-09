# USAR IMAGEM OFICIAL DA NVIDIA (JÁ VEM COM CUDA 12.1 E COMPILADORES)
FROM nvidia/cuda:12.1.1-devel-ubuntu22.04

# CONFIGURAÇÕES DE AMBIENTE
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# 1. INSTALAR DEPENDÊNCIAS DE SISTEMA (FFMPEG, GIT, PYTHON 3.11)
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3.11 \
    python3.11-dev \
    python3-pip \
    ffmpeg \
    git \
    build-essential \
    cmake \
    wget \
    && ln -s /usr/bin/python3.11 /usr/bin/python \
    && rm -rf /var/lib/apt/lists/*

# ATUALIZAR PIP
RUN python -m pip install --upgrade pip

# 2. INSTALAR PYTORCH (VERSÃO LINUX/CUDA 12.1)
# Instalamos antes para garantir que o WhisperX encontre o Torch correto
RUN pip install torch==2.1.2 torchvision==0.16.2 torchaudio==2.1.2 --index-url https://download.pytorch.org/whl/cu121

# 3. INSTALAR LLAMA-CPP-PYTHON (COMPILAÇÃO NATIVA)
# Aqui a mágica acontece. Como estamos no Linux com 'devel', compilamos do zero para máxima performance.
ENV CMAKE_ARGS="-DGGML_CUDA=on"
ENV FORCE_CMAKE=1
RUN pip install llama-cpp-python --no-cache-dir

# 4. INSTALAR RESTANTE DAS DEPENDÊNCIAS
# Copiamos apenas o requirements primeiro para aproveitar o cache do Docker
COPY requirements.txt .

# Removemos pacotes conflitantes do requirements se houver (truque de engenharia)
# e instalamos o resto.
RUN grep -v "torch" requirements.txt > requirements_no_torch.txt && \
    grep -v "llama-cpp-python" requirements_no_torch.txt > requirements_final.txt && \
    pip install -r requirements_final.txt

# 5. COPIAR CÓDIGO FONTE
WORKDIR /app
COPY . .

# CRIA DIRETÓRIOS NECESSÁRIOS
RUN mkdir -p /app/models /app/output /app/temp

# COMANDO PADRÃO (Pode ser sobrescrito pelo docker-compose)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]