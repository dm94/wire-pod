import os
import json
import time
import uuid
import logging
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel
import uvicorn

# Configuración de logs
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("hermes-vector-bridge")

# Intento de importar AIAgent desde hermes-agent
try:
    from run_agent import AIAgent
except ImportError:
    logger.error("No se pudo encontrar 'run_agent.py' de hermes-agent.")
    logger.error("Asegúrate de ejecutar este script desde la raíz del repositorio hermes-agent.")
    AIAgent = None

app = FastAPI(title="Hermes-Vector Bridge")

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatCompletionRequest(BaseModel):
    model: str
    messages: List[ChatMessage]
    temperature: Optional[float] = 1.0
    top_p: Optional[float] = 1.0
    max_tokens: Optional[int] = None
    stream: Optional[bool] = False

# Almacén de agentes por sesión
agents = {}

def get_agent(session_id: str, model: str) -> AIAgent:
    # Si el agente no existe o el modelo cambió, creamos uno nuevo
    # Usamos hermes-agent con los parámetros confirmados en su implementación
    if session_id not in agents or agents[session_id].model != model:
        logger.info(f"Creando nuevo agente para sesión {session_id} con modelo {model}")

        # Cargar persona de Vector si existe
        ephemeral_prompt = ""
        persona_path = "vector_soul.md"
        if os.path.exists(persona_path):
            with open(persona_path, "r", encoding="utf-8") as f:
                ephemeral_prompt = f.read()

        try:
            # Estos argumentos están presentes en run_agent.py aunque no en sus ejemplos básicos
            agents[session_id] = AIAgent(
                model=model if (model and model != "hermes") else "openai/gpt-4o-mini",
                max_iterations=10,
                quiet_mode=True,
                ephemeral_system_prompt=ephemeral_prompt
            )
        except Exception as e:
            logger.error(f"Error al inicializar AIAgent: {e}")
            raise HTTPException(status_code=500, detail=f"Error al inicializar Hermes Agent: {e}")

    return agents[session_id]

@app.post("/v1/chat/completions")
async def chat_completions(request: ChatCompletionRequest):
    if AIAgent is None:
        raise HTTPException(status_code=500, detail="Hermes Agent no está disponible")

    if not request.messages:
        raise HTTPException(status_code=400, detail="No se enviaron mensajes")

    # wire-pod suele enviar el último mensaje como la consulta del usuario
    user_query = request.messages[-1].content

    # Identificador de sesión para mantener memoria en Hermes
    session_id = "vector-robot-session"

    agent = get_agent(session_id, request.model)

    try:
        logger.info(f"Procesando consulta: {user_query[:50]}...")
        # run_conversation devuelve un diccionario con los resultados del proceso
        result = agent.run_conversation(user_query)
        final_response = result.get("final_response", "")

        # Formatear respuesta estilo OpenAI compatible con wire-pod
        response = {
            "id": f"chatcmpl-{uuid.uuid4()}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": request.model,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": final_response
                    },
                    "finish_reason": "stop"
                }
            ],
            "usage": {
                "prompt_tokens": result.get("prompt_tokens", 0),
                "completion_tokens": result.get("completion_tokens", 0),
                "total_tokens": result.get("total_tokens", 0)
            }
        }
        return response
    except Exception as e:
        logger.error(f"Error durante la conversación: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/v1/models")
async def list_models():
    return {
        "object": "list",
        "data": [
            {"id": "hermes", "object": "model", "created": int(time.time()), "owned_by": "hermes"},
            {"id": "openai/gpt-4o-mini", "object": "model", "created": int(time.time()), "owned_by": "hermes"}
        ]
    }

if __name__ == "__main__":
    port = int(os.environ.get("BRIDGE_PORT", 8000))
    logger.info(f"Iniciando puente Hermes-Vector en el puerto {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)
