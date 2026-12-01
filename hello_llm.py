from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client()

for name in ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash",
             "gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]:
    try:
        r = client.models.generate_content(model=name, contents="Reply with exactly: OK")
        print(f"{name}: WORKS -> {r.text.strip()}")
    except Exception as e:
        print(f"{name}: FAIL -> {str(e)[:150]}")
