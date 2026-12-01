import hashlib, os, time
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import errors
from pydantic import BaseModel, ValidationError

load_dotenv()
MODELS = [m.strip() for m in os.environ["GEMINI_MODELS"].split(",") if m.strip()]
CACHE = Path("data/cache"); CACHE.mkdir(parents=True, exist_ok=True)
_client = genai.Client()

def _generate(prompt: str, schema: type[BaseModel]):
    last = None
    for _ in range(2):
        for model in MODELS:
            try:
                return _client.models.generate_content(
                    model=model, contents=prompt,
                    config={"response_mime_type": "application/json", "response_schema": schema},
                )
            except errors.APIError as e:
                if e.code in (429, 500, 503):
                    print(f"[llm] {model} -> {e.code}, trying next")
                    last = e
                    continue
                raise
        time.sleep(5)
    raise last

def ask_json(prompt: str, schema: type[BaseModel], retries: int = 1):
    key = hashlib.sha256(f"{schema.__name__}|{prompt}".encode()).hexdigest()[:16]
    path = CACHE / f"{key}.json"
    if path.exists():
        return schema.model_validate_json(path.read_text(encoding="utf-8"))
    err = None
    for _ in range(retries + 1):
        resp = _generate(prompt, schema)
        try:
            obj = schema.model_validate_json(resp.text)
            path.write_text(obj.model_dump_json(indent=2), encoding="utf-8")
            return obj
        except ValidationError as e:
            err = e
            prompt += f"\n\nPrevious output was invalid: {e}\nReturn valid JSON only."
    raise err
