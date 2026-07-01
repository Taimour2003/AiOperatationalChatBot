import os
import json
import re
from typing import Dict, Any, Optional
from openai import OpenAI
from dotenv import load_dotenv

from app.schemas.llm import ExtractedIntentSchema, ActionEnum, DataModel, IdentifierModel
from app.llm.prompts import SYSTEM_PROMPT, validate_business_rules

load_dotenv()


def _extract_email(text: str) -> Optional[str]:
    match = re.search(r"([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})", text)
    return match.group(1).strip() if match else None


def _extract_phone(text: str) -> Optional[str]:
    match = re.search(r"(\+?\d[\d\s().-]{4,})", text)
    return match.group(1).strip() if match else None


def _extract_quoted_value(text: str) -> Optional[str]:
    match = re.search(r'"([^"]+)"', text)
    return match.group(1).strip() if match else None


def _infer_name_from_email(email: Optional[str]) -> Optional[str]:
    if not email:
        return None

    local_part = email.split("@", 1)[0]
    parts = [part for part in re.split(r"[._-]+", local_part) if part]
    if not parts:
        return None

    return parts[0].lower()


def _build_fallback_intent(user_command: str) -> Optional[ExtractedIntentSchema]:
    command = user_command.strip()
    lowered = command.lower()

    if re.search(r"\b(add|create|insert)\b", lowered) and re.search(r"\buser\b", lowered):
        email = _extract_email(command) or _extract_quoted_value(command)
        phone = _extract_phone(command)
        name = _infer_name_from_email(email)
        missing_fields = []
        if not email:
            missing_fields.append("email")
        if not phone:
            missing_fields.append("phone")

        return ExtractedIntentSchema(
            action=ActionEnum.ADD,
            identifier=IdentifierModel(),
            data=DataModel(name=name, email=email, phone=phone),
            update_field=None,
            update_value=None,
            missing_fields=missing_fields,
        )

    if re.search(r"\b(remove|delete|erase)\b", lowered) and re.search(r"\buser\b", lowered):
        quoted_value = _extract_quoted_value(command)
        email = _extract_email(command) or (quoted_value if "@" in (quoted_value or "") else None)
        phone = _extract_phone(command) or (quoted_value if (quoted_value or "").startswith("+") else None)
        name = quoted_value if not email and not phone and quoted_value else None

        identifier = IdentifierModel(email=email, phone=phone, name=name)
        return ExtractedIntentSchema(action=ActionEnum.DELETE, identifier=identifier, data=DataModel())

    update_match = re.search(
        r"\bupdate\b\s+([A-Za-z0-9._@+\-]+(?:['']?s)?)\s+(city|email|phone|name)\s+to\s+(.+)$",
        command,
        re.IGNORECASE,
    )
    if update_match:
        target = update_match.group(1).strip()
        field = update_match.group(2).lower()
        value = update_match.group(3).strip().strip('"')

        target = re.sub(r"['']s$", "", target, flags=re.IGNORECASE)  # samantha's → samantha
        target = re.sub(r"s$", "", target, flags=re.IGNORECASE)

        identifier = IdentifierModel()
        if "@" in target:
            identifier.email = target
        elif re.match(r"^\+?\d", target):
            identifier.phone = target
        else:
            identifier.name = target

        data = DataModel(**{field: value})
        return ExtractedIntentSchema(
            action=ActionEnum.UPDATE,
            identifier=identifier,
            data=data,
            update_field=field,
            update_value=value,
        )

    return None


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
    fallback_intent = _build_fallback_intent(user_command)
    if fallback_intent is not None:
        return {"status": "success", "data": fallback_intent.model_dump()}

    try:
        raw_output = call_llm_api(user_command)
        clean_json = extract_json_from_raw_text(raw_output)
        intent_object = ExtractedIntentSchema(**clean_json)
        validated_schema = validate_business_rules(intent_object)

        if validated_schema.action == ActionEnum.ADD:
            required_add_fields = ["name", "email", "phone"]
            missing = [field_name for field_name in required_add_fields if not getattr(validated_schema.data, field_name)]
            if not validated_schema.data.name and validated_schema.data.email:
                validated_schema.data.name = _infer_name_from_email(validated_schema.data.email)
                if validated_schema.data.name:
                    missing = [field_name for field_name in missing if field_name != "name"]
            validated_schema.missing_fields = missing
        else:
            validated_schema.missing_fields = []

        return {"status": "success", "data": validated_schema.model_dump()}
    except Exception as err:
        return {"status": "error", "message": str(err)}
