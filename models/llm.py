
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

def get_llm():

    llm = ChatGroq(
        model="openai/gpt-oss-120b",
        temperature=1,
        max_retries=2
    )

    return llm

def get_vision_llm():

    llm = ChatGroq(
        model="qwen/qwen3.8-27b",
        temperature=0,
        max_retries=2
    )

    return llm
