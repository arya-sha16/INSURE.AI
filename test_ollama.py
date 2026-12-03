
import requests

url = "http://localhost:11434/api/generate"

data = {
    "model": "qwen2.5:3b",
    "prompt": "Reply with: Qwen connection successful!",
    "stream": False
}

response = requests.post(url, json=data, timeout=180)

if response.status_code == 200:
    print("SUCCESS!")
    print(response.json()["response"])
else:
    print("ERROR:", response.text)
