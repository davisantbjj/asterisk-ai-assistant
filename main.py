from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Agente IA Asterisk", description="Backend para controle do agente de voz")

class QuestionRequest(BaseModel):
    question: str

@app.get("/")
def read_root():
    return {"status": "ok", "message": "Backend IA Rodando"}

@app.post("/ask")
def ask(request: QuestionRequest):
    # TODO: Integrar com Ollama aqui no futuro
    # Por enquanto devolvemos um mock
    return {
        "answer": f"Você perguntou: {request.question}. Esta é uma resposta simulada. Em breve integraremos com o Ollama local."
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
