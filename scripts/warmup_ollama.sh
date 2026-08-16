#!/bin/bash
# warmup_ollama.sh
# Pré-carrega o modelo no Ollama para eliminar o "cold start" na primeira ligação.
# Execute após o docker-compose up: ./scripts/warmup_ollama.sh

set -e

OLLAMA_URL="${OLLAMA_URL:-http://localhost:11434}"
OLLAMA_MODEL="${OLLAMA_MODEL:-qwen2.5:7b}"

echo "Pré-carregando modelo ${OLLAMA_MODEL} no Ollama..."
echo "Isso pode levar alguns segundos na primeira vez..."

curl -s -X POST "${OLLAMA_URL}/api/generate" \
    -H "Content-Type: application/json" \
    -d "{
        \"model\": \"${OLLAMA_MODEL}\",
        \"prompt\": \"ok\",
        \"stream\": false,
        \"options\": {\"num_predict\": 1}
    }" > /dev/null

echo "Modelo ${OLLAMA_MODEL} carregado e pronto!"
