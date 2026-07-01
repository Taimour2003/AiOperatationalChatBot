import httpx

API_KEY = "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" 

def test_api_key():
    print("Testing Groq API Key...")

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "llama-3.3-70b-versatile",  # Groq ka best free model
        "messages": [
            {"role": "user", "content": "Say hello in one word"}
        ],
        "max_tokens": 10,
        "temperature": 0.1
    }

    response = httpx.post(
        "https://api.groq.com/openai/v1/chat/completions",
        json=payload,
        headers=headers,
        timeout=30.0
    )

    print(f"Status Code: {response.status_code}")

    if response.status_code == 200:
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        print(f"✅ SUCCESS - Response: {content}")
    else:
        print(f"❌ Error: {response.text}")

if __name__ == "__main__":
    test_api_key()