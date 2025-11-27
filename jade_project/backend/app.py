# app.py - VERSÃO COMPLETA COM VOZ (BASE64) E VISÃO
import os
import base64
import io
import shutil
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from PIL import Image
from jade.core import JadeAgent
from jade.scholar_agent import ScholarAgent

print("Iniciando a J.A.D.E. com FastAPI...")
agent = JadeAgent()
print("J.A.D.E. pronta para receber requisições.")

app = FastAPI(title="J.A.D.E. API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

# Dicionário global para armazenar sessões de usuários
user_sessions = {}
scholar_sessions = {} # Armazena instâncias de ScholarAgent por usuário

class UserRequest(BaseModel):
    user_input: str
    image_base64: str | None = None
    user_id: str | None = None

class ScholarRequest(BaseModel):
    user_id: str
    target: str | None = None # URL, Tópico ou Texto
    action: str | None = None # ingest, summarize, mindmap, podcast, debate, quiz, flashcards, handout
    mode: str | None = "lecture" # Para podcast/debate

def get_scholar_agent(user_id: str):
    if user_id not in scholar_sessions:
        print(f"Criando novo Agente Scholar para: {user_id}")
        scholar_sessions[user_id] = ScholarAgent()
    return scholar_sessions[user_id]

def encode_file_base64(filepath):
    if filepath and os.path.exists(filepath):
        print(f"Codificando arquivo: {filepath}")
        with open(filepath, "rb") as f:
            encoded = base64.b64encode(f.read()).decode('utf-8')
        return encoded
    return None

@app.post("/chat")
def handle_chat(request: UserRequest):
    try:
        # Gerenciamento de sessão
        user_id = request.user_id if request.user_id else "default_user"
        if user_id not in user_sessions:
            print(f"Nova sessão criada para: {user_id}")
            # Inicializa com o prompt do sistema do agente
            user_sessions[user_id] = [agent.system_prompt]

        current_history = user_sessions[user_id]

        vision_context = None
        if request.image_base64:
            try:
                header, encoded_data = request.image_base64.split(",", 1)
                image_bytes = base64.b64decode(encoded_data)
                pil_image = Image.open(io.BytesIO(image_bytes))
                vision_context = agent.image_handler.process_pil_image(pil_image)
            except Exception as img_e:
                print(f"Erro ao processar imagem Base64: {img_e}")
                vision_context = "Houve um erro ao analisar a imagem."

        final_user_input = request.user_input if request.user_input else "Descreva a imagem em detalhes."

        bot_response_text, audio_path, updated_history = agent.respond(
            history=current_history,
            user_input=final_user_input,
            user_id=user_id,
            vision_context=vision_context
        )

        # Atualiza o histórico da sessão
        user_sessions[user_id] = updated_history

        # LÓGICA DO ÁUDIO: Converte o arquivo MP3 gerado para Base64
        audio_base64 = None
        if audio_path and os.path.exists(audio_path):
            audio_base64 = encode_file_base64(audio_path)
            os.remove(audio_path) # Limpa arquivo

        return {
            "success": True,
            "bot_response": bot_response_text,
            "audio_base64": audio_base64
        }
    except Exception as e:
        print(f"Erro crítico no endpoint /chat: {e}")
        return {"success": False, "error": str(e)}

@app.post("/scholar")
def handle_scholar(request: ScholarRequest):
    try:
        user_id = request.user_id
        scholar = get_scholar_agent(user_id)

        response = {"success": True, "message": "", "data": None, "file_base64": None, "file_type": None}

        if request.action == "ingest":
            if not request.target:
                raise HTTPException(status_code=400, detail="Target is required for ingest.")
            success = scholar.ingest(request.target)
            if success:
                response["message"] = f"Conteúdo sobre '{request.target}' processado com sucesso!"
            else:
                response["success"] = False
                response["message"] = "Falha ao processar conteúdo. Tente outro link ou tópico."

        elif request.action == "summarize":
            summary = scholar.summarize()
            response["message"] = "Resumo gerado."
            response["data"] = summary

        elif request.action == "mindmap":
            path = scholar.mindmap()
            if path:
                response["message"] = "Mapa Mental gerado."
                response["file_base64"] = encode_file_base64(path)
                response["file_type"] = "image/png"
                os.remove(path) # Clean up file
            else:
                response["success"] = False
                response["message"] = "Erro ao gerar Mapa Mental."

        elif request.action == "podcast" or request.action == "debate":
            mode = "debate" if request.action == "debate" else "lecture"
            path = scholar.podcast(mode=mode)
            if path:
                response["message"] = f"Áudio ({mode}) gerado."
                response["file_base64"] = encode_file_base64(path)
                response["file_type"] = "audio/mp3"
                os.remove(path) # Clean up file
            else:
                response["success"] = False
                response["message"] = "Erro ao gerar áudio."

        elif request.action == "quiz":
            quiz = scholar.quiz()
            response["message"] = "Quiz gerado."
            response["data"] = quiz

        elif request.action == "flashcards":
            path = scholar.flashcards()
            if path:
                response["message"] = "Flashcards (.apkg) gerados."
                response["file_base64"] = encode_file_base64(path)
                response["file_type"] = "application/octet-stream"
                response["filename"] = path # Enviar nome do arquivo para download
                os.remove(path) # Clean up file
            else:
                response["success"] = False
                response["message"] = "Erro ao gerar Flashcards."

        elif request.action == "handout":
            path = scholar.handout()
            if path:
                response["message"] = "Apostila PDF gerada."
                response["file_base64"] = encode_file_base64(path)
                response["file_type"] = "application/pdf"
                os.remove(path) # Clean up file
            else:
                response["success"] = False
                response["message"] = "Erro ao gerar Apostila (gere o Resumo primeiro)."

        else:
            response["success"] = False
            response["message"] = "Ação inválida."

        return response

    except Exception as e:
        print(f"Erro no Scholar Agent: {e}")
        return {"success": False, "error": str(e)}

# Mount frontend directory
# IMPORTANT: This must be the last route/mount to avoid shadowing API endpoints
frontend_path = os.path.join(os.path.dirname(__file__), "frontend")
if os.path.exists(frontend_path):
    print(f"Montando frontend estático em: {frontend_path}")
    # Mount at root "/" to serve index.html and assets directly
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
else:
    print(f"⚠️ Frontend não encontrado em: {frontend_path}")
    @app.get("/")
    def root():
        return {"message": "Servidor J.A.D.E. com FastAPI está online. Frontend não encontrado."}

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 7860))
    print(f"Iniciando o servidor Uvicorn em http://0.0.0.0:{port}")
    uvicorn.run(app, host="0.0.0.0", port=port)
