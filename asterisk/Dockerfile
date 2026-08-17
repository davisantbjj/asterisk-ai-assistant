FROM ubuntu:22.04

# Evita prompts interativos durante o apt
ENV DEBIAN_FRONTEND=noninteractive

# ── 1. Instala dependências do sistema ────────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
    asterisk \
    gettext-base \
    && rm -rf /var/lib/apt/lists/*

# ── 2. Copia as configurações do Asterisk ────────────────────────────────────
COPY asterisk/config/pjsip.conf.tpl  /etc/asterisk/pjsip.conf.tpl
COPY asterisk/config/extensions.conf /etc/asterisk/extensions.conf
COPY asterisk/config/logger.conf     /etc/asterisk/logger.conf

# ── 3. Cria diretório de sons em pt_BR ───────────────────────────────────────
RUN mkdir -p /var/lib/asterisk/sounds/pt_BR

# ── 4. Copia e configura o entrypoint ────────────────────────────────────────
COPY asterisk/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Portas: SIP (5060 UDP) — RTP é configurado via docker-compose
EXPOSE 5060/udp

ENTRYPOINT ["/entrypoint.sh"]
