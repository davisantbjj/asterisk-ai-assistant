#!/bin/bash
# download_piper.sh
# Baixa o binário do Piper (Linux x86_64) e o modelo de voz pt_BR.
# Executado durante o docker build.

set -e

PIPER_VERSION="2023.11.14-2"
PIPER_MODEL_NAME="${PIPER_MODEL_NAME:-pt_BR-faber-medium}"
INSTALL_DIR="/opt/piper"

echo "Baixando Piper v${PIPER_VERSION}..."
mkdir -p "${INSTALL_DIR}/models"

wget -q \
    "https://github.com/rhasspy/piper/releases/download/${PIPER_VERSION}/piper_linux_x86_64.tar.gz" \
    -O /tmp/piper.tar.gz

tar -xzf /tmp/piper.tar.gz -C "${INSTALL_DIR}" --strip-components=1
rm /tmp/piper.tar.gz
chmod +x "${INSTALL_DIR}/piper"

echo "Baixando modelo de voz ${PIPER_MODEL_NAME}..."
BASE_URL="https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/faber/medium"

wget -q "${BASE_URL}/${PIPER_MODEL_NAME}.onnx" \
    -O "${INSTALL_DIR}/models/${PIPER_MODEL_NAME}.onnx"

wget -q "${BASE_URL}/${PIPER_MODEL_NAME}.onnx.json" \
    -O "${INSTALL_DIR}/models/${PIPER_MODEL_NAME}.onnx.json"

echo "Piper instalado em ${INSTALL_DIR}"
echo "Modelo: ${INSTALL_DIR}/models/${PIPER_MODEL_NAME}.onnx"
