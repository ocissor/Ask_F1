from fastapi import FastAPI, Request
from pydantic import BaseModel, Field
from typing import Optional
from langchain_core.messages import HumanMessage, AIMessage
import sys 
import uuid 
import pickle
from fastapi.responses import StreamingResponse
from langgraph.types import Command
from graphs.F1_analyser_graph import f1_agent_graph

conversation_histories = {}

app = FastAPI()


class ChatRequest(BaseModel):
    thread_id: str = Field(..., description="Unique identifier for the conversation thread")
    user_input: str = Field(..., description="User's input message")

@app.get("/")
async def chat_endpoint():

    return {"response": "Welcome to the Travel Assistant AI! How can I help you today?"}

@app.post("/chat")
async def chat_endpoint(user_request : ChatRequest):
    # Append user message to state
    if user_request.thread_id is None or user_request.thread_id == "":
        user_request.thread_id = str(uuid.uuid4())
    
    if user_request.thread_id not in conversation_histories:
        conversation_histories[user_request.thread_id] = []

    user_input = user_request.user_input
    thread_id = user_request.thread_id

    input_data = {
        "user_input": user_input,
        "messages": conversation_histories[thread_id]
    }

    config = {"configurable": {"thread_id": thread_id}}

    async def stream_graph():
        async for step in f1_agent_graph.astream(input_data, config=config):
            conversation_histories[thread_id] = list(step.get('messages', []))
            print(f"Step: {step}")
            yield pickle.dumps(step)

    return StreamingResponse(stream_graph(), media_type="application/octet-stream")


