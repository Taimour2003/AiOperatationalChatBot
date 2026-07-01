import os
import json
import re
from typing import Dict, Any
from openai import OpenAI
from dotenv import load_dotenv

from .schemas import ExtractedIntentSchema, ActionEnum
from .PromptConfig import SYSTEM_PROMPT, validate_business_rules

load_dotenv()

def call_llm_api(user_message: str) -> str:
    """Direct Groq API call wrapper."""
    client = OpenAI(
        base_url="https://api.groq.com/openai/v1",
        api_key=os.getenv("GROQ_API_KEY"),
    )
    
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message}
        ],
        temperature=0.0
    )
    return response.choices[0].message.content

def extract_json_from_raw_text(raw_text: str) -> Dict[str, Any]:
    try:
        match = re.search(r"\{.*\}", raw_text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        return json.loads(raw_text)
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse text into valid JSON.") from e

def run_intent_pipeline(user_command: str) -> Dict[str, Any]:
    try:
        raw_output = call_llm_api(user_command)
        clean_json = extract_json_from_raw_text(raw_output)
        intent_object = ExtractedIntentSchema(**clean_json)
        validated_schema = validate_business_rules(intent_object)

        # Recalculate missing fields on the backend to avoid stale LLM-generated list values.
        if validated_schema.action == ActionEnum.ADD:
            required_add_fields = ["name", "email", "phone"]
            missing = []
            for field_name in required_add_fields:
                if not getattr(validated_schema.data, field_name):
                    missing.append(field_name)
            validated_schema.missing_fields = missing
        else:
            validated_schema.missing_fields = []
        
        return {"status": "success", "data": validated_schema.model_dump()}
    except Exception as err:
        return {"status": "error", "message": str(err)}
    
    
# =====================================================================
# 🧪 ISOLATED PIPELINE TEST RUNNER
# =====================================================================
if __name__ == "__main__":
    print("\n" + "="*50)
    print("🚀 RUNNING PHASE 2 PIPELINE TEST CASES VIA GROQ")
    print("="*50)
    
    # Check if API Key exists
    if not os.getenv("GROQ_API_KEY"):
        print("⚠️ Error: Please set GROQ_API_KEY in your .env file first!")
    else:
        # -----------------------------------------------------------------
        # TEST CASE 1: ADD USER (Natural language input with messy structure)
        # Expected: Action="add", name="John Smith", email="john.smith@xyz.com", phone="+92332"
        # -----------------------------------------------------------------
        prompt_1 = "Hey, can you please add the user 'john.smith@xyz.com' with phone number '+92332' and set his name to John Smith"
        res_1 = run_intent_pipeline(prompt_1)
        print(f"\n📥 [Test Prompt 1]: {prompt_1}")
        print(f"📦 [Pipeline Result]: {json.dumps(res_1, indent=4)}")
        
        # -----------------------------------------------------------------
        # TEST CASE 2: UPDATE USER (Testing target identification & mutation)
        # Expected: Action="update", identifier="samantha", city="Cordoba"
        # -----------------------------------------------------------------
        prompt_2 = "Kindly update samanthas city to Cordoba right now."
        res_2 = run_intent_pipeline(prompt_2)
        print(f"\n📥 [Test Prompt 2]: {prompt_2}")
        print(f"📦 [Pipeline Result]: {json.dumps(res_2, indent=4)}")

        # -----------------------------------------------------------------
        # TEST CASE 3: DELETE USER (Testing removal by a unique token)
        # Expected: Action="delete", identifier="alex123@gmail.com"
        # -----------------------------------------------------------------
        prompt_3 = "can you remove the user alex123@gmail.com"
        res_3 = run_intent_pipeline(prompt_3)
        print(f"\n📥 [Test Prompt 3]: {prompt_3}")
        print(f"📦 [Pipeline Result]: {json.dumps(res_3, indent=4)}")
        
    print("\n" + "="*50)
    print("🏁 TESTS COMPLETED")
    print("="*50)