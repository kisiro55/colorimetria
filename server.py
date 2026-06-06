import os
import base64
import json
import re

from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage

load_dotenv()

app = FastAPI(title="Colorimetria Formula Extractor")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PROMPT = """You are a paint formula reader for an autobody shop in Argentina. Analyze this handwritten formula card image and extract all information.

## Card structure

The card has a header section at the top with fields like:
- Marca: car brand (e.g. "Peugeot 308", "Ford Focus", "VW Golf")
- Código Terminal or similar: the car manufacturer's color code (e.g. "KTQ", "A1", "Z7")
- Código Pintura or similar: the paint supplier code
- Color: the color name (e.g. "Mondou Met.", "Rojo Fuego")

Below the header is a table with numbered rows (1), 2), 3) ...).
Each row has two main columns:
- "Básico": contains BOTH the color code AND the amount in grams, written together in the same cell
- "Peso": cumulative running scale weight — IGNORE this column entirely

## Two paint systems — identify which one this card uses

**Autocolor 2K line** — codes are short numbers, NO "352-91" entry:
- Code examples: 848, 884, 920, 900, 907, 938, 930, 992, 5600, 857
- Codes may be written with a trailing dash (e.g. "848-") — the dash is handwriting style, NOT part of the code
- Output the code as-is without the trailing dash: "848", not "848-"

**Glasurit 55 line** — HAS "352-91" as one of the entries (usually first or early):
- Code examples: 352-91, 99-19, 99-10, 929, 974, M1, 552, 098, 427, 353
- "352-91" is the thinner/diluyente — include it in the rows, do NOT skip it
- The prefix "55-" is NOT written on the card but is implied for this system

Detect paint_system: if any row contains the code "352-91" → "glasurit_55", otherwise → "autocolor_2k".

## Reading amounts

Amounts are handwritten in grams and may use:
- European decimal notation: comma as separator (e.g. "18,5" = 18.5)
- Superscript zero or a bar: "25⁰" or "25°" = 25.0
- Fractions: "½" = 0.5, so "18½" = 18.5
- Plain integers: "42" = 42.0

## Output format

Return ONLY valid JSON — no markdown fences, no explanation, nothing else:
{
  "brand": "Peugeot 308",
  "color_code": "KTQ",
  "paint_code": "Mondou Met.",
  "color_name": "AK ICI",
  "paint_system": "glasurit_55",
  "rows": [
    {"code": "352-91", "grams": 17.5},
    {"code": "99-19", "grams": 42.0},
    {"code": "M1", "grams": 8.5}
  ]
}

For an Autocolor 2K example:
{
  "brand": "Ford Focus",
  "color_code": "A1",
  "paint_code": "Rojo",
  "color_name": "Rojo Fuego",
  "paint_system": "autocolor_2k",
  "rows": [
    {"code": "848", "grams": 25.0},
    {"code": "920", "grams": 12.5},
    {"code": "900", "grams": 6.0}
  ]
}

## Rules
- Always use a period as the decimal separator in output (never a comma)
- Include EVERY row you can read, even if partially legible; make your best guess if unclear
- Skip only the "Peso" column values — use only the amounts from the "Básico" column
- Do NOT add the "55-" prefix to codes; output codes exactly as written on the card
- Do NOT include trailing dashes in Autocolor codes
- If a header field is not visible or illegible, use an empty string ""
"""


@app.post("/api/extract-formula")
async def extract_formula(file: UploadFile = File(...)):
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        return JSONResponse(
            status_code=400,
            content={"error": "ANTHROPIC_API_KEY is not configured on the server."},
        )

    try:
        image_bytes = await file.read()
    except Exception as e:
        return JSONResponse(
            status_code=400,
            content={"error": f"Failed to read uploaded file: {str(e)}"},
        )

    # Determine media type — fall back to jpeg if unknown/unsupported
    content_type = file.content_type or "image/jpeg"
    if content_type not in ("image/jpeg", "image/png", "image/gif", "image/webp"):
        content_type = "image/jpeg"

    image_b64 = base64.standard_b64encode(image_bytes).decode("utf-8")

    try:
        llm = ChatAnthropic(
            model="claude-opus-4-8",
            api_key=api_key,
            max_tokens=1024,
        )

        message = HumanMessage(
            content=[
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": content_type,
                        "data": image_b64,
                    },
                },
                {
                    "type": "text",
                    "text": PROMPT,
                },
            ]
        )

        response = llm.invoke([message])
        raw_text = response.content

    except Exception as e:
        return JSONResponse(
            status_code=400,
            content={"error": f"Claude API error: {str(e)}"},
        )

    # Parse JSON from the response — strip accidental markdown fences first
    try:
        cleaned = raw_text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            lines = [ln for ln in lines if not ln.strip().startswith("```")]
            cleaned = "\n".join(lines).strip()

        # Try direct parse first, fall back to regex extraction
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            json_match = re.search(r'\{.*\}', cleaned, re.DOTALL)
            if not json_match:
                raise ValueError("No JSON object found in response")
            data = json.loads(json_match.group())

        rows = data.get("rows", [])

        # Coerce grams to float and normalise European decimals
        for row in rows:
            try:
                row["grams"] = float(str(row["grams"]).replace(",", "."))
            except (ValueError, TypeError):
                row["grams"] = 0.0

        return {
            "brand": data.get("brand", ""),
            "color_code": data.get("color_code", ""),
            "paint_code": data.get("paint_code", ""),
            "color_name": data.get("color_name", ""),
            "paint_system": data.get("paint_system", ""),
            "rows": rows,
            "raw_text": raw_text,
        }

    except Exception as e:
        return JSONResponse(
            status_code=400,
            content={
                "error": f"Could not parse Claude's response as JSON: {str(e)}",
                "raw_text": raw_text,
            },
        )


@app.get("/")
def index():
    """Serve the single-page app so phone and desktop hit the same origin."""
    return FileResponse(os.path.join(os.path.dirname(__file__), "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
