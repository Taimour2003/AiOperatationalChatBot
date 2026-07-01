import os
import json
import re
from typing import Dict, Any
from openai import OpenAI
from dotenv import load_dotenv

from app.schemas.llm import ExtractedIntentSchema, ActionEnum
from app.llm.prompts import SYSTEM_PROMPT, validate_business_rules

load_dotenv()


def call_llm_api(user_message: str) -> str:
    client = OpenAI(
        base_url="https://api.groq.com/openai/v1",
        api_key=os.getenv("GROQ_API_KEY"),
    )

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0.0,
    )
    return response.choices[0].message.content


def extract_json_from_raw_text(raw_text: str) -> Dict[str, Any]:
    try:
        match = re.search(r"\{.*\}", raw_text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        return json.loads(raw_text)
    except json.JSONDecodeError as e:
        raise ValueError("Failed to parse text into valid JSON.") from e


def run_intent_pipeline(user_command: str) -> Dict[str, Any]:
    try:
        raw_output = call_llm_api(user_command)
        clean_json = extract_json_from_raw_text(raw_output)
        intent_object = ExtractedIntentSchema(**clean_json)
        validated_schema = validate_business_rules(intent_object)

        if validated_schema.action == ActionEnum.ADD:
            required_add_fields = ["name", "email", "phone"]
            missing = [field_name for field_name in required_add_fields if not getattr(validated_schema.data, field_name)]
            validated_schema.missing_fields = missing
        else:
            validated_schema.missing_fields = []

        return {"status": "success", "data": validated_schema.model_dump()}
    except Exception as err:
        return {"status": "error", "message": str(err)}
