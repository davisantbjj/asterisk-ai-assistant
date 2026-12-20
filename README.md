# 🤖 AI Phone Agent

Um **agente de inteligência artificial acessível por telefone**, construído com ferramentas 100% locais e open-source. Ligue de qualquer celular com Linphone e converse com uma IA usando apenas a sua voz.

> Desenvolvido com ❤️ usando Asterisk, Ollama, Whisper e Piper.

---

## 🎯 O que é este projeto?

```
📱 Linphone (iPhone/Android)
      │  SIP
      ▼
☎️  Asterisk (PBX)
      │
      ├── 1 → 🕐 Hora de Brasília
      ├── 2 → 📅 Data de hoje
      └── 3 → 🤖 Falar com IA
                  │
                  ├─ 🎤 Grava sua voz
                  ├─ 📝 Whisper (Speech-to-Text)
                  ├─ 🧠 Ollama + Qwen2.5 (LLM)
                  └─ 🔊 Piper (Text-to-Speech)
```

**Tudo roda localmente** — sem custo de API. A única chamada externa é um fallback de voz (Google Translate TTS), usado só se o Piper falhar.

---

## 🛠️ Stack Tecnológico

| Componente | Tecnologia | Descrição |
|---|---|---|
| **Telefonia** | [Asterisk 20+](https://www.asterisk.org/) | PBX open-source |
| **Cliente SIP** | [Linphone](https://www.linphone.org/) | App gratuito iOS/Android |
| **LLM** | [Ollama](https://ollama.ai/) + Qwen2.5 7B | LLM rodando localmente |
| **Voz → Texto** | [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | Transcrição eficiente |
| **Texto → Voz** | [Piper](https://github.com/rhasspy/piper) | Voz humana pt_BR |
| **Backend** | Python (servidor FastAGI) | Liga o Asterisk ao Whisper, ao Ollama e ao Piper |
| **Orquestração** | Docker + docker-compose | Sobe Asterisk, backend e Ollama juntos |

---

## 📋 Pré-requisitos

- [Docker](https://docs.docker.com/get-docker/) e [Docker Compose](https://docs.docker.com/compose/install/)
- GPU NVIDIA com o [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/) (o `docker-compose.yml` reserva a GPU para o Ollama; sem GPU, remova o bloco `deploy` do serviço `ollama`)
- [Linphone](https://www.linphone.org/) instalado no celular
- Porta **5060 UDP** e **10000-10100 UDP** liberadas no firewall

---

## 🚀 Como Rodar

### 1. Clone o repositório

```bash
git clone https://github.com/davisantbjj/asterisk-ai-assistant.git
cd asterisk-ai-assistant
```

### 2. Configure as variáveis de ambiente

```bash
cp .env.example .env
```

Edite o `.env` com suas configurações:

```env
SIP_USERNAME=1002
SIP_PASSWORD=sua_senha_forte_aqui   # ⚠️ Troque isso!
OLLAMA_MODEL=qwen2.5:7b
PIPER_MODEL_NAME=pt_BR-faber-medium
AGENT_NAME=Davi IA
```

### 3. Suba os containers

```bash
docker-compose up --build
```

> Na primeira execução, o Piper e o modelo de voz serão baixados automaticamente (~150 MB).

### 4. Baixe o modelo no Ollama (se ainda não tiver)

```bash
# Em outro terminal:
docker exec -it $(docker ps -qf "name=ollama") ollama pull qwen2.5:7b
```

### 5. Pré-aqueça o modelo (opcional, mas recomendado)

```bash
./scripts/warmup_ollama.sh
```

Isso elimina o "cold start" de ~30s na primeira ligação.

### 6. Configure o Linphone no celular

1. Abra o Linphone → Assistente → **Usar conta SIP**
2. Preencha:
   - **Servidor SIP:** IP da sua máquina (ex: `192.168.1.100`)
   - **Usuário:** valor de `SIP_USERNAME` (ex: `1002`)
   - **Senha:** valor de `SIP_PASSWORD`
3. Ligue para o ramal **1001**

### 7. Interaja com o menu

- Pressione **1** → ouve a hora de Brasília
- Pressione **2** → ouve a data de hoje
- Pressione **3** → fala com a IA!
  - Após o beep, faça sua pergunta
  - Aguarde ~20 segundos pela resposta
  - Pressione **1** para voltar ao menu ou **0** para encerrar

---

## 📁 Estrutura do Projeto

```
asterisk-ai-assistant/
├── .env.example              # Template de configuração
├── docker-compose.yml        # Orquestra Asterisk + backend + Ollama
│
├── asterisk/
│   ├── Dockerfile
│   ├── entrypoint.sh         # Inicialização do container
│   ├── config/
│   │   ├── pjsip.conf.tpl    # Configuração SIP (gerada a partir do .env)
│   │   ├── extensions.conf   # Menu da URA (ramal 1001)
│   │   └── logger.conf
│   └── sounds/
│
├── backend/
│   ├── Dockerfile
│   ├── server.py             # Servidor FastAGI: grava, transcreve, consulta o LLM e responde em voz
│   └── requirements.txt
│
├── scripts/
│   ├── download_piper.sh     # Baixa o Piper durante o build
│   ├── warmup_ollama.sh      # Pré-aquece o Ollama
│   └── tcp_proxy.py
│
└── shared_audio/             # Áudios trocados entre Asterisk e backend
```

---

## ⚙️ Variáveis de Ambiente

| Variável | Padrão | Descrição |
|---|---|---|
| `SIP_USERNAME` | `1002` | Ramal SIP do cliente |
| `SIP_PASSWORD` | — | **Obrigatório.** Senha forte para o ramal |
| `OLLAMA_URL` | `http://ollama:11434/api/generate` | Endpoint do Ollama |
| `OLLAMA_MODEL` | `qwen2.5:7b` | Modelo LLM a usar |
| `PIPER_MODEL_NAME` | `pt_BR-faber-medium` | Modelo de voz Piper |
| `AGENT_NAME` | `Assistente Virtual` | Nome da IA (usado no System Prompt) |
| `RTP_PORT_START` | `10000` | Início da faixa de portas RTP |
| `RTP_PORT_END` | `10100` | Fim da faixa de portas RTP |

---

## 🔒 Segurança

- ⚠️ **Nunca commite o arquivo `.env`** — ele já está no `.gitignore`
- Use uma senha forte em `SIP_PASSWORD` (mínimo 12 caracteres)
- Em produção, coloque o servidor atrás de um firewall
- O Ollama **não expõe porta ao host** por padrão no docker-compose

---

## 🐛 Troubleshooting

**Linphone não conecta:**
```bash
# Verifique se o Asterisk está rodando
docker-compose logs asterisk | grep "Asterisk Ready"
# Verifique as portas
docker-compose ps
```

**IA não responde (timeout):**
```bash
# Verifique se o Ollama tem o modelo
docker exec -it $(docker ps -qf "name=ollama") ollama list
# Pré-aqueça o modelo
./scripts/warmup_ollama.sh
```

**Áudio do menu não toca:**
```bash
# Acesse o container e regenere o áudio
docker exec -it $(docker ps -qf "name=asterisk") bash
ls /var/lib/asterisk/sounds/pt_BR/
```

---

## 📄 Licença

MIT License — use, modifique e distribua livremente.

---

## 🤝 Contribuindo

Pull Requests são bem-vindos! Algumas ideias para contribuir:
- Suporte a outros idiomas (Piper tem modelos para muitas línguas)
- Integração com banco de dados para histórico de conversas
- Interface web para visualizar as transcrições
- Suporte a múltiplos ramais com agentes especializados

---

## 👤 Autor

Davi Santana Loz – [LinkedIn](https://www.linkedin.com/in/davi-santana-loz-b33819206/) · [GitHub](https://github.com/davisantbjj)
