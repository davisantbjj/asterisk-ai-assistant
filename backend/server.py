#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import socketserver
import os
import subprocess
import urllib.parse
import requests
from datetime import datetime, timezone, timedelta

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

OLLAMA_URL    = os.getenv("OLLAMA_URL",   "http://ollama:11434/api/generate")
OLLAMA_MODEL  = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
AGENT_NAME    = os.getenv("AGENT_NAME",   "Assistente Virtual")
TMP_DIR       = "/tmp/shared"

os.makedirs(TMP_DIR, exist_ok=True)

PIPER_EXE_LINUX   = "/opt/piper/piper"
PIPER_MODEL_NAME  = os.getenv("PIPER_MODEL_NAME", "pt_BR-faber-medium")
PIPER_MODEL_LINUX = f"/opt/piper/models/{PIPER_MODEL_NAME}.onnx"

SYSTEM_PROMPT = (
    f"Você é {AGENT_NAME}, um assistente virtual de voz. "
    "Responda de forma clara, concisa e amigável, SEMPRE em português do Brasil. "
    "Suas respostas devem ser curtas (máximo 2 frases), pois serão lidas em voz alta por telefone. "
    "Não use emojis, listas, markdown ou símbolos especiais. Apenas texto corrido."
)

print("Carregando modelo Whisper...")
from faster_whisper import WhisperModel
model = WhisperModel("base", device="cpu", compute_type="int8")
print("Modelo Whisper carregado com sucesso!")

def text_to_speech(text, outfile):
    safe_text = text.replace("'", "").replace('"', '').replace('\n', ' ').strip()
    raw_audio = None

    if os.path.exists(PIPER_EXE_LINUX):
        cmd = f"echo '{safe_text}' | {PIPER_EXE_LINUX} --model {PIPER_MODEL_LINUX} --output-raw"
        result = subprocess.run(cmd, shell=True, capture_output=True)
        if result.stdout and len(result.stdout) > 100:
            raw_audio = result.stdout

    if raw_audio:
        subprocess.run(
            ["ffmpeg", "-y", "-f", "s16le", "-ar", "22050", "-ac", "1",
             "-i", "pipe:0", "-ar", "8000", "-ac", "1", outfile],
            input=raw_audio, capture_output=True
        )
    else:
        safe_url = urllib.parse.quote(text[:200])
        url = f"https://translate.google.com/translate_tts?ie=UTF-8&tl=pt-BR&client=tw-ob&q={safe_url}"
        mp3_tmp = outfile.replace(".wav", ".mp3")
        os.system(f'wget -q -U "Mozilla/5.0" -O "{mp3_tmp}" "{url}"')
        os.system(f'ffmpeg -y -i "{mp3_tmp}" -ar 8000 -ac 1 -acodec pcm_s16le "{outfile}" >/dev/null 2>&1')
        if os.path.exists(mp3_tmp):
            os.remove(mp3_tmp)

class FastAGIHandler(socketserver.StreamRequestHandler):
    def agi_send(self, cmd):
        print(f"--> {cmd}")
        self.wfile.write((cmd + "\n").encode('utf-8'))
        self.wfile.flush()
        resp = self.rfile.readline().decode('utf-8').strip()
        print(f"<-- {resp}")
        return resp

    def record_audio(self, filename, silence=3, maxduration=30):
        self.agi_send('STREAM FILE beep ""')
        return self.agi_send(f'RECORD FILE {filename} wav "#" {maxduration * 1000} 0 s={silence}')

    def play_audio(self, filepath_no_ext):
        self.agi_send(f'STREAM FILE {filepath_no_ext} ""')

    def say(self, text):
        out = f"{TMP_DIR}/tts_out.wav"
        text_to_speech(text, out)
        if os.path.exists(out) and os.path.getsize(out) > 0:
            self.play_audio(f"{TMP_DIR}/tts_out")

    def speech_to_text(self, wav_file):
        try:
            wav_16k = wav_file.replace(".wav", "_16k.wav")
            subprocess.run(
                ["ffmpeg", "-y", "-i", wav_file, "-ar", "16000", "-ac", "1", wav_16k],
                capture_output=True
            )
            target = wav_16k if (os.path.exists(wav_16k) and os.path.getsize(wav_16k) > 0) else wav_file

            segments, _ = model.transcribe(target, language="pt", beam_size=5)
            texto = " ".join([seg.text for seg in segments]).strip()

            if os.path.exists(wav_16k):
                os.remove(wav_16k)
            return texto
        except Exception as e:
            print(f"Erro no Whisper: {e}")
            return ""

    def ask_ollama(self, question):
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
            resp = requests.post(OLLAMA_URL, json=payload, timeout=180)
            return resp.json().get("response", "Desculpe, não consegui gerar uma resposta.").strip()
        except Exception as e:
            print(f"Erro no Ollama: {e}")
            return "Estou com dificuldades técnicas no momento. Por favor, tente mais tarde."

    def handle(self):
        env = {}
        while True:
            line = self.rfile.readline().decode('utf-8').strip()
            if not line:
                break
            if ":" in line:
                key, val = line.split(":", 1)
                env[key.strip()] = val.strip()

        action = env.get("agi_network_script", "").split("/")[-1]
        print(f"Recebida chamada FastAGI para a ação: {action}")

        br_tz = timezone(timedelta(hours=-3))
        now   = datetime.now(br_tz)

        try:
            if action == "hora":
                h = now.strftime("%H")
                m = now.strftime("%M")
                texto = f"No horário de Brasília, agora são {h} horas"
                if m != "00":
                    texto += f" e {m} minutos"
                self.say(texto + ".")

            elif action == "data":
                meses = ["", "janeiro", "fevereiro", "março", "abril", "maio", "junho",
                         "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
                dias_semana = ["segunda-feira", "terça-feira", "quarta-feira",
                               "quinta-feira", "sexta-feira", "sábado", "domingo"]
                self.say(f"Hoje é {dias_semana[now.weekday()]}, dia {now.day} de {meses[now.month]} de {now.year}.")

            elif action == "ia":
                self.say("Pode fazer sua pergunta após o sinal.")
                rec_file = f"{TMP_DIR}/rec_user"
                rec_wav  = f"{rec_file}.wav"

                if os.path.exists(rec_wav):
                    os.remove(rec_wav)

                self.record_audio(rec_file)

                if os.path.exists(rec_wav) and os.path.getsize(rec_wav) > 1000:
                    self.say("Aguarde um momento, estou pensando.")
                    pergunta = self.speech_to_text(rec_wav)
                    print(f"Usuário perguntou: {pergunta}")
                    if pergunta and len(pergunta.strip()) > 3:
                        resposta = self.ask_ollama(pergunta)
                        print(f"Ollama respondeu: {resposta}")
                        self.say(resposta)
                    else:
                        self.say("Não consegui entender sua pergunta. Por favor, fale mais alto e tente novamente.")
                else:
                    self.say("Não recebi nenhuma pergunta. Por favor, tente novamente.")

            elif action == "pos_acao":
                self.say("Deseja voltar ao menu principal? Digite 1. Para encerrar a ligação, digite 0.")

            elif action == "tchau":
                self.say("Obrigado pela ligação. Até logo!")

            else:
                self.say("Opção inválida.")
        except Exception as e:
            print(f"Erro ao processar chamada: {e}")

if __name__ == "__main__":
    menu_wav = f"{TMP_DIR}/menu-custom.wav"
    if not os.path.exists(menu_wav):
        print("Gerando áudio do menu principal...")
        menu_text = f"Olá! Sou o {AGENT_NAME}. Digite 1 para saber a hora. Digite 2 para saber a data. Digite 3 para falar com nossa inteligência artificial."
        text_to_speech(menu_text, menu_wav)
        print("Áudio do menu gerado com sucesso!")

    HOST, PORT = "0.0.0.0", 4573
    socketserver.TCPServer.allow_reuse_address = True
    server = socketserver.ThreadingTCPServer((HOST, PORT), FastAGIHandler)
    print(f"Servidor FastAGI rodando em {HOST}:{PORT}...")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Desligando servidor...")
        server.shutdown()
