#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
agent.py — Script AGI do Asterisk
Responsável por: TTS (Piper), STT (faster-whisper) e integração com Ollama.

Configuração via variáveis de ambiente (lê do arquivo .env automaticamente).
"""

import sys
import os
import subprocess
import urllib.parse
import requests
from datetime import datetime, timezone, timedelta

# Carrega o .env se existir (útil em desenvolvimento fora do Docker)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # Em produção as env vars já estarão injetadas pelo Docker

# ─── Configurações (todas via env vars) ──────────────────────────────────────
OLLAMA_URL    = os.getenv("OLLAMA_URL",   "http://localhost:11434/api/generate")
OLLAMA_MODEL  = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
AGENT_NAME    = os.getenv("AGENT_NAME",   "Assistente Virtual")
TMP_DIR       = "/tmp"

# Piper TTS — suporta Linux (Docker) e Windows (WSL local)
PIPER_IS_WINDOWS  = os.getenv("PIPER_IS_WINDOWS", "false").lower() == "true"
PIPER_MODEL_NAME  = os.getenv("PIPER_MODEL_NAME", "pt_BR-faber-medium")
# Linux/Docker
PIPER_EXE_LINUX   = "/opt/piper/piper"
PIPER_MODEL_LINUX  = f"/opt/piper/models/{PIPER_MODEL_NAME}.onnx"
# Windows/WSL (fallback)
PIPER_EXE_WIN     = os.getenv("PIPER_EXE_WIN",   "")
PIPER_MODEL_WIN   = os.getenv("PIPER_MODEL_WIN",  "")

SYSTEM_PROMPT = (
    f"Você é {AGENT_NAME}, um assistente virtual de voz. "
    "Responda de forma clara, concisa e amigável, SEMPRE em português do Brasil. "
    "Suas respostas devem ser curtas (máximo 2 frases), pois serão lidas em voz alta por telefone. "
    "Não use emojis, listas, markdown ou símbolos especiais. Apenas texto corrido."
)

# ─── Funções AGI ──────────────────────────────────────────────────────────────

def agi_read_vars():
    """Lê e descarta as variáveis iniciais obrigatórias do Asterisk."""
    while True:
        line = sys.stdin.readline().strip()
        if not line:
            break

def agi_send(cmd):
    """Envia um comando AGI ao Asterisk e retorna a resposta."""
    sys.stdout.write(cmd + "\n")
    sys.stdout.flush()
    return sys.stdin.readline().strip()

def record_audio(filename, silence=3, maxduration=30):
    """Toca o beep e grava o áudio do usuário via AGI."""
    agi_send('STREAM FILE beep ""')
    return agi_send(
        f'RECORD FILE {filename} wav "#" {maxduration * 1000} 0 s={silence}'
    )

def play_audio(filepath_no_ext):
    """Manda o Asterisk tocar um arquivo (caminho sem extensão)."""
    agi_send(f'STREAM FILE {filepath_no_ext} ""')

# ─── TTS (Piper) ──────────────────────────────────────────────────────────────

def text_to_speech(text, outfile):
    """
    Converte texto em fala usando Piper.
    - Linux/Docker: usa o binário /opt/piper/piper
    - Windows/WSL:  chama piper.exe via cmd.exe
    Fallback para Google TTS se Piper falhar.
    """
    safe_text = text.replace("'", "").replace('"', '').replace('\n', ' ').strip()
    raw_audio = None

    if PIPER_IS_WINDOWS and PIPER_EXE_WIN and PIPER_MODEL_WIN:
        # Modo Windows/WSL: chama piper.exe via cmd.exe
        cmd = (
            f"echo {safe_text} | "
            f"cmd.exe /c '{PIPER_EXE_WIN} --model {PIPER_MODEL_WIN} --output-raw'"
        )
        result = subprocess.run(cmd, shell=True, capture_output=True)
        if result.stdout and len(result.stdout) > 100:
            raw_audio = result.stdout
    else:
        # Modo Linux/Docker: usa binário nativo
        if os.path.exists(PIPER_EXE_LINUX):
            cmd = f"echo '{safe_text}' | {PIPER_EXE_LINUX} --model {PIPER_MODEL_LINUX} --output-raw"
            result = subprocess.run(cmd, shell=True, capture_output=True)
            if result.stdout and len(result.stdout) > 100:
                raw_audio = result.stdout

    if raw_audio:
        # Piper gera PCM s16le 22050Hz → converte para 8000Hz (padrão Asterisk)
        subprocess.run(
            ["ffmpeg", "-y", "-f", "s16le", "-ar", "22050", "-ac", "1",
             "-i", "pipe:0", "-ar", "8000", "-ac", "1", outfile],
            input=raw_audio, capture_output=True
        )
    else:
        # Fallback: Google TTS
        safe_url = urllib.parse.quote(text[:200])
        url = f"https://translate.google.com/translate_tts?ie=UTF-8&tl=pt-BR&client=tw-ob&q={safe_url}"
        mp3_tmp = outfile.replace(".wav", ".mp3")
        os.system(f'wget -q -U "Mozilla/5.0" -O "{mp3_tmp}" "{url}"')
        os.system(f'ffmpeg -y -i "{mp3_tmp}" -ar 8000 -ac 1 -acodec pcm_s16le "{outfile}" >/dev/null 2>&1')
        if os.path.exists(mp3_tmp):
            os.remove(mp3_tmp)

def say(text):
    """Gera áudio com Piper e manda o Asterisk tocar."""
    out = f"{TMP_DIR}/tts_out.wav"
    text_to_speech(text, out)
    if os.path.exists(out) and os.path.getsize(out) > 0:
        play_audio(f"{TMP_DIR}/tts_out")

# ─── STT (faster-whisper) ─────────────────────────────────────────────────────

def speech_to_text(wav_file):
    """
    Transcreve áudio usando faster-whisper.
    Converte para 16000Hz antes de passar ao modelo (Asterisk grava em 8000Hz).
    """
    try:
        wav_16k = wav_file.replace(".wav", "_16k.wav")
        subprocess.run(
            ["ffmpeg", "-y", "-i", wav_file, "-ar", "16000", "-ac", "1", wav_16k],
            capture_output=True
        )
        target = wav_16k if (os.path.exists(wav_16k) and os.path.getsize(wav_16k) > 0) else wav_file

        from faster_whisper import WhisperModel
        model = WhisperModel("base", device="cpu", compute_type="int8")
        segments, _ = model.transcribe(target, language="pt", beam_size=5)
        texto = " ".join([seg.text for seg in segments]).strip()

        if os.path.exists(wav_16k):
            os.remove(wav_16k)
        return texto
    except Exception:
        return ""

# ─── Ollama ───────────────────────────────────────────────────────────────────

def ask_ollama(question):
    """Envia pergunta ao Ollama e retorna a resposta."""
    try:
        payload = {
            "model": OLLAMA_MODEL,
            "prompt": question,
            "system": SYSTEM_PROMPT,
            "stream": False,
            "options": {
                "num_predict": 80,
                "temperature": 0.7,
                "top_p": 0.9
            }
        }
        resp = requests.post(OLLAMA_URL, json=payload, timeout=45)
        return resp.json().get("response", "Desculpe, não consegui gerar uma resposta.").strip()
    except Exception:
        return "Estou com dificuldades técnicas no momento. Por favor, tente mais tarde."

# ─── Lógica Principal ─────────────────────────────────────────────────────────

def main():
    agi_read_vars()
    action = sys.argv[1] if len(sys.argv) > 1 else ""

    br_tz = timezone(timedelta(hours=-3))
    now   = datetime.now(br_tz)

    if action == "hora":
        h = now.strftime("%H")
        m = now.strftime("%M")
        texto = f"No horário de Brasília, agora são {h} horas"
        if m != "00":
            texto += f" e {m} minutos"
        say(texto + ".")

    elif action == "data":
        meses = ["", "janeiro", "fevereiro", "março", "abril", "maio", "junho",
                 "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
        dias_semana = ["segunda-feira", "terça-feira", "quarta-feira",
                       "quinta-feira", "sexta-feira", "sábado", "domingo"]
        say(f"Hoje é {dias_semana[now.weekday()]}, dia {now.day} de {meses[now.month]} de {now.year}.")

    elif action == "ia":
        say("Pode fazer sua pergunta após o sinal.")
        rec_file = f"{TMP_DIR}/rec_user"
        rec_wav  = f"{rec_file}.wav"

        if os.path.exists(rec_wav):
            os.remove(rec_wav)

        record_audio(rec_file)

        if os.path.exists(rec_wav) and os.path.getsize(rec_wav) > 1000:
            say("Aguarde um momento, estou pensando.")
            pergunta = speech_to_text(rec_wav)
            if pergunta and len(pergunta.strip()) > 3:
                resposta = ask_ollama(pergunta)
                say(resposta)
            else:
                say("Não consegui entender sua pergunta. Por favor, fale mais alto e tente novamente.")
        else:
            say("Não recebi nenhuma pergunta. Por favor, tente novamente.")

    elif action == "pos_acao":
        say("Deseja voltar ao menu principal? Digite 1. Para encerrar a ligação, digite 0.")

    elif action == "tchau":
        say("Obrigado pela ligação. Até logo!")

    else:
        say("Opção inválida.")

if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        pass  # Canal SIP fechado antes da resposta — encerra silenciosamente
    except Exception:
        pass
