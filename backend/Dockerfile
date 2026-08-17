FROM python:3.10-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    wget \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

ARG PIPER_MODEL_NAME=pt_BR-faber-medium
ENV PIPER_MODEL_NAME=${PIPER_MODEL_NAME}
COPY scripts/download_piper.sh /tmp/download_piper.sh
RUN chmod +x /tmp/download_piper.sh && /tmp/download_piper.sh

COPY backend/server.py /app/server.py

WORKDIR /app
EXPOSE 4573

CMD ["python", "-u", "server.py"]
