FROM ubuntu:22.04

# Evita prompts interativos durante o apt
ENV DEBIAN_FRONTEND=noninteractive

# ── 1. Instala dependências do sistema ────────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
    asterisk \
    python3 \
    python3-pip \
    ffmpeg \
    wget \
    curl \
    gettext-base \
    && rm -rf /var/lib/apt/lists/*

# ── 2. Instala dependências Python do AGI ────────────────────────────────────
COPY asterisk/agi/requirements.txt /tmp/requirements.txt
RUN pip3 install --no-cache-dir -r /tmp/requirements.txt

# ── 3. Baixa Piper e modelo de voz ───────────────────────────────────────────
ARG PIPER_MODEL_NAME=pt_BR-faber-medium
ENV PIPER_MODEL_NAME=${PIPER_MODEL_NAME}
COPY scripts/download_piper.sh /tmp/download_piper.sh
RUN chmod +x /tmp/download_piper.sh && /tmp/download_piper.sh

# ── 4. Copia as configurações do Asterisk ────────────────────────────────────
COPY asterisk/config/pjsip.conf.tpl  /etc/asterisk/pjsip.conf.tpl
COPY asterisk/config/extensions.conf /etc/asterisk/extensions.conf
COPY asterisk/config/logger.conf     /etc/asterisk/logger.conf

# ── 5. Copia os scripts AGI ──────────────────────────────────────────────────
COPY asterisk/agi/ /app/agi/

# ── 6. Cria diretório de sons em pt_BR ───────────────────────────────────────
RUN mkdir -p /var/lib/asterisk/sounds/pt_BR

# ── 7. Copia e configura o entrypoint ────────────────────────────────────────
COPY asterisk/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Portas: SIP (5060 UDP) — RTP é configurado via docker-compose
EXPOSE 5060/udp

ENTRYPOINT ["/entrypoint.sh"]
