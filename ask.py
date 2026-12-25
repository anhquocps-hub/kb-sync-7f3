"""Hỏi thử bot: python ask.py "How do I add a YouTube video?" """
import os
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import types

import uploader

# Nguyên văn trong đề, không được sửa
SYSTEM_PROMPT = """You are OptiBot, the customer-support bot for OptiSigns.com.
• Tone: helpful, factual, concise.
• Only answer using the uploaded docs.
• Max 5 bullet points; else link to the doc.
• Cite up to 3 "Article URL:" lines per reply."""

load_dotenv()
# Tự thử lại khi Gemini quá tải (503)
retry = types.HttpRetryOptions(attempts=5, initial_delay=2, max_delay=15, http_status_codes=[503])
client = genai.Client(api_key=os.environ["API_KEY"], http_options=types.HttpOptions(retry_options=retry))
question = sys.argv[1] if len(sys.argv) > 1 else "How do I add a YouTube video?"

response = client.models.generate_content(
    model=os.environ.get("MODEL", "gemini-3.6-flash"),
    contents=question,
    config=types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=[
            types.Tool(
                file_search=types.FileSearch(
                    file_search_store_names=[uploader.get_store(client)]
                )
            )
        ],
    ),
)
print("Q:", question)
print(response.text)
