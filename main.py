import base64
import binascii
import json
import os
import re
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from openai import OpenAI

APP_NAME = "cronics-ai-backend"
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
MAX_IMAGE_BYTES = 8 * 1024 * 1024

app = FastAPI(title="Cronics AI Chart Study Backend", version="1.0.0")


class StudyRequest(BaseModel):
    market: str = Field(min_length=1, max_length=30)
    timeframe: str = Field(min_length=1, max_length=10)
    image_base64: str = Field(min_length=20)
    mime_type: str = "image/jpeg"
    learning_history: list[dict[str, Any]] = Field(default_factory=list, max_length=8)
    purpose: str = "educational_chart_study"


def extract_output_text(response: Any) -> str:
    # The SDK exposes output_text for Responses API text output.
    value = getattr(response, "output_text", None)
    if value:
        return value
    # Defensive fallback for SDK response shapes.
    chunks = []
    for item in getattr(response, "output", []) or []:
        for part in getattr(item, "content", []) or []:
            if getattr(part, "type", "") == "output_text":
                chunks.append(getattr(part, "text", ""))
    return "\n".join(chunks).strip()


@app.get("/")
def root():
    return {
        "service": APP_NAME,
        "status": "online",
        "message": "Cronics educational chart-study backend is running.",
        "analysis_endpoint": "POST /"
    }


@app.get("/health")
def health():
    return {"ok": True, "service": APP_NAME}


@app.post("/")
async def analyse_chart(payload: StudyRequest, request: Request):
    if payload.purpose != "educational_chart_study":
        raise HTTPException(status_code=400, detail="Unsupported request purpose.")

    allowed_mime = {"image/jpeg", "image/png", "image/webp"}
    if payload.mime_type not in allowed_mime:
        raise HTTPException(status_code=415, detail="Use a JPEG, PNG, or WEBP chart image.")

    try:
        image_bytes = base64.b64decode(payload.image_base64, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(status_code=400, detail="Image data is not valid base64.")

    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds the 8 MB limit.")

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=503, detail="Backend is deployed but OPENAI_API_KEY is not configured.")

    # Only recent, compact learning notes are sent; they are context, not model training.
    history = []
    for row in payload.learning_history[-8:]:
        history.append({
            "market": str(row.get("market", ""))[:30],
            "timeframe": str(row.get("timeframe", ""))[:10],
            "assessment": str(row.get("assessment", ""))[:500],
            "summary": str(row.get("summary", ""))[:700],
            "feedback": str(row.get("feedback", ""))[:80],
        })

    prompt = f"""
You are the educational chart-study explainer inside Cronics.
Market label supplied by the user: {payload.market}
Timeframe label supplied by the user: {payload.timeframe}

Study the uploaded chart image and explain only what is visibly supported.
Do NOT provide buy/sell/hold instructions, entry or exit points, price targets,
position sizing, leverage, or a recommendation to make a financial transaction.
Do not claim the chart is live or that you know future prices. If labels, candles,
indicators, or prices are unreadable, say so clearly. Do not invent values.

Use the learning notes only to compare the style/consistency of earlier explanations.
They are not verified outcomes and do not constitute model training.
Learning notes (may be empty): {json.dumps(history, ensure_ascii=False)}

Return ONLY a valid JSON object with exactly these string fields:
{{
  "assessment": "A short neutral educational heading, such as 'Range-bound structure observed'.",
  "summary": "A concise explanation of visible structure, uncertainty, and what cannot be concluded.",
  "confidence": "Low, Medium, or High, followed by a brief reason."
}}
Confidence means confidence in reading the image, NOT probability of market direction.
""".strip()

    try:
        client = OpenAI(api_key=api_key)
        response = client.responses.create(
            model=MODEL,
            store=False,
            input=[{
                "role": "user",
                "content": [
                    {"type": "input_text", "text": prompt},
                    {
                        "type": "input_image",
                        "image_url": f"data:{payload.mime_type};base64,{payload.image_base64}",
                        "detail": "high"
                    }
                ]
            }]
        )
        text = extract_output_text(response)
        if not text:
            raise RuntimeError("The AI returned an empty response.")

        # Remove optional markdown fences if a model returns them.
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE)
        try:
            result = json.loads(cleaned)
        except json.JSONDecodeError:
            result = {
                "assessment": "Chart explanation received",
                "summary": cleaned[:4000],
                "confidence": "Not rated"
            }

        return {
            "assessment": str(result.get("assessment", "Educational observation unavailable."))[:300],
            "summary": str(result.get("summary", "No summary returned."))[:4000],
            "confidence": str(result.get("confidence", "Not rated"))[:200]
        }

    except HTTPException:
        raise
    except Exception as exc:
        # Do not return secrets or raw provider request details to the app.
        print(f"AI request failed: {type(exc).__name__}: {exc}")
        raise HTTPException(status_code=502, detail="AI request failed. Check the server logs and model/API configuration.")
