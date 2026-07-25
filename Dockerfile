# ---- Build Stage ----
FROM python:3.12-slim AS builder

WORKDIR /app

# 安装系统依赖（sentence-transformers 需要 libgomp1）
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# 先复制依赖文件，利用 Docker 层缓存
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# ---- Runtime Stage ----
FROM python:3.12-slim AS runtime

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# 从 builder 阶段复制已安装的包
COPY --from=builder /usr/local/lib/python3.12/site-packages/ /usr/local/lib/python3.12/site-packages/
COPY --from=builder /usr/local/bin/ /usr/local/bin/

# 复制应用代码
COPY config.py main.py app.py web_ui.py .
COPY agent/ ./agent/
COPY knowledge/laws/ ./knowledge/laws/
COPY knowledge/indexes/ ./knowledge/indexes/

EXPOSE 8000

CMD ["python", "main.py"]
