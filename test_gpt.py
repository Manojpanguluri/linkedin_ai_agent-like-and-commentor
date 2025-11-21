import openai
import os
from dotenv import load_dotenv

load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")

try:
    response = openai.ChatCompletion.create(
        model="gpt-4",
        messages=[{"role": "user", "content": "Say something smart about AI."}],
        temperature=0.7,
        max_tokens=60
    )
    print("GPT Response:", response.choices[0].message.content.strip())
except Exception as e:
    print("❌ GPT failed:", e)
