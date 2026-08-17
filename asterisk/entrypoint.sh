#!/bin/bash
set -e

echo "=== Agente IA por Telefone — Iniciando ==="

# ── 1. Gera pjsip.conf a partir do template usando variáveis de ambiente ──────
echo "[1/2] Gerando pjsip.conf..."
envsubst '${SIP_USERNAME} ${SIP_PASSWORD} ${EXTERNAL_IP}' \
    < /etc/asterisk/pjsip.conf.tpl \
    > /etc/asterisk/pjsip.conf
echo "      pjsip.conf gerado para o ramal ${SIP_USERNAME}"

# ── 2. Inicia o Asterisk em foreground ───────────────────────────────────────
echo "[2/2] Iniciando Asterisk..."
exec asterisk -f -vvv
