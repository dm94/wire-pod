import os
import json
import time
import uuid
import logging
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, Request, HTTPException, Header
from pydantic import BaseModel
import uvicorn

# Log configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("hermes-vector-bridge")

# Attempt to import AIAgent from hermes-agent
# AIAgent is defined in run_agent.py at the root of the hermes-agent repo
try:
    from run_agent import AIAgent
except ImportError:
    logger.error("Could not find 'run_agent.py' from hermes-agent.")
    logger.error("Please ensure this script is run from the root of the hermes-agent repository.")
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

# Agent session store to maintain persistent memory per robot
agents = {}

def get_agent(session_id: str, model: str) -> AIAgent:
    # If the agent doesn't exist or the model changed, create a new one
    if session_id not in agents or agents[session_id].model != model:
        logger.info(f"Creating new agent for session {session_id} with model {model}")

        # Load Vector persona if it exists
        ephemeral_prompt = ""
        persona_path = "vector_soul.md"
        if os.path.exists(persona_path):
            try:
                with open(persona_path, "r", encoding="utf-8") as f:
                    ephemeral_prompt = f.read()
            except Exception as e:
                logger.warning(f"Could not read {persona_path}: {e}")

        try:
            # Note: Arguments confirmed from hermes-agent's run_agent.py implementation
            agents[session_id] = AIAgent(
                model=model if (model and model != "hermes") else "openai/gpt-4o-mini",
                max_iterations=10,
                quiet_mode=True,
                ephemeral_system_prompt=ephemeral_prompt
            )
        except Exception as e:
            logger.error(f"Error initializing AIAgent: {e}")
            raise HTTPException(status_code=500, detail=f"Error initializing Hermes Agent: {e}")

    return agents[session_id]

@app.post("/v1/chat/completions")
async def chat_completions(request: ChatCompletionRequest, x_vector_esn: Optional[str] = Header(None)):
    if AIAgent is None:
        raise HTTPException(status_code=500, detail="Hermes Agent not available")

    if not request.messages:
        raise HTTPException(status_code=400, detail="No messages provided")

    # wire-pod usually sends the last message as the user query
    user_query = request.messages[-1].content

    # Use Vector's serial number (ESN) as session ID if provided in headers
    # otherwise use a default session.
    session_id = x_vector_esn or "default-vector-session"

    agent = get_agent(session_id, request.model)

    try:
        logger.info(f"Processing query for session {session_id}: {user_query[:50]}...")
        # run_conversation returns a result dictionary with final_response and usage stats
        result = agent.run_conversation(user_query)
        final_response = result.get("final_response", "")

        # Format as OpenAI-style response compatible with wire-pod's custom provider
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
        logger.error(f"Error during conversation: {e}")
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
    # Get port from environment or default to 8000
    port = int(os.environ.get("BRIDGE_PORT", 8000))
    logger.info(f"Starting Hermes-Vector bridge on port {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)
