#!/bin/bash
set -e

echo "=== Agente IA por Telefone — Iniciando ==="

# ── 1. Gera pjsip.conf a partir do template usando variáveis de ambiente ──────
echo "[1/4] Gerando pjsip.conf..."
envsubst '${SIP_USERNAME} ${SIP_PASSWORD}' \
    < /etc/asterisk/pjsip.conf.tpl \
    > /etc/asterisk/pjsip.conf
echo "      pjsip.conf gerado para o ramal ${SIP_USERNAME}"

# ── 2. Gera o áudio do menu em pt_BR via Piper ────────────────────────────────
MENU_WAV="/var/lib/asterisk/sounds/pt_BR/menu-custom.wav"
if [ ! -f "${MENU_WAV}" ]; then
    echo "[2/4] Gerando áudio do menu..."
    MENU_TEXT="Olá! Sou o ${AGENT_NAME}. Digite 1 para saber a hora. Digite 2 para saber a data. Digite 3 para falar com nossa inteligência artificial."
    echo "${MENU_TEXT}" | \
        /opt/piper/piper \
        --model "/opt/piper/models/${PIPER_MODEL_NAME}.onnx" \
        --output-raw | \
        ffmpeg -y -f s16le -ar 22050 -ac 1 -i pipe:0 -ar 8000 -ac 1 "${MENU_WAV}" \
        >/dev/null 2>&1
    echo "      Áudio do menu gerado."
else
    echo "[2/4] Áudio do menu já existe, pulando."
fi

# ── 3. Copia agent.py para o diretório AGI ────────────────────────────────────
echo "[3/4] Copiando script AGI..."
cp /app/agi/agent.py /var/lib/asterisk/agi-bin/agent.py
chmod +x /var/lib/asterisk/agi-bin/agent.py

# ── 4. Inicia o Asterisk em foreground ───────────────────────────────────────
echo "[4/4] Iniciando Asterisk..."
exec asterisk -f -vvv
