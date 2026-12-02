# BeadStudio 运行镜像：Python 后端 + 前端构建产物 + Node（PinDou 转换要用）
FROM node:22-bookworm-slim AS frontend
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    BEAD_DATA=/data \
    PORT=7860

# PinDou 转换靠 node 子进程；不装也能跑，只是「平涂转换」会退回纯 Python 实现
RUN apt-get update \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
COPY --from=frontend /build/frontend/dist ./frontend/dist

RUN mkdir -p /data
EXPOSE 7860

# $PORT 由托管平台注入（Hugging Face 固定 7860，Render 会给你一个随机端口）
CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
