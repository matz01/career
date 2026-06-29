import anthropic
import json

_SYSTEM_PROMPT = (
    "Sei un career advisor esperto. Valuta il fit tra il CV e l'offerta di lavoro. "
    "Rispondi SOLO con JSON valido nel formato: "
    "{\"score\": <1-10>, \"motivazione\": \"<1-2 righe>\", "
    "\"punti_forti\": [\"<skill>\"], \"gap\": [\"<skill>\"]}"
)

def score_job(cv_text: str, job: dict) -> dict:
    client = anthropic.Anthropic()
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=512,
        system=_SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": (
                f"CV:\n{cv_text}\n\n"
                f"Offerta: {job.get('titolo', 'N/A')} @ {job.get('azienda', 'N/A')}\n"
                f"{job.get('descrizione', '')}"
            )
        }]
    )
    return json.loads(response.content[0].text)
