import os
import time
import httpx


class WatsonxProvider:

    def __init__(self):

        self.api_key = (
            os.getenv("WATSONX_APIKEY")
            or os.getenv("WATSONX_API_KEY")
            or os.getenv("IBM_CLOUD_API_KEY")
        )

        self.project_id = os.getenv(
            "WATSONX_PROJECT_ID"
        )

        self.url = (
            os.getenv("WATSONX_URL")
            or "https://us-south.ml.cloud.ibm.com"
        ).rstrip("/")

        self.model_id = (
            os.getenv("WATSONX_MODEL_ID")
            or "ibm/granite-4-h-small"
        )

        self.token = None
        self.token_expiry = 0

        if not self.api_key:
            raise ValueError("Watsonx API key unavailable")

        if not self.project_id:
            raise ValueError("Project ID unavailable")


    def authenticate(self):

        if self.token and time.time() < self.token_expiry:
            return self.token

        response = httpx.post(
            "https://iam.cloud.ibm.com/identity/token",
            headers={
                "Accept": "application/json",
                "Content-Type":
                    "application/x-www-form-urlencoded"
            },
            data={
                "grant_type":
                    "urn:ibm:params:oauth:grant-type:apikey",
                "apikey": self.api_key
            },
            timeout=30
        )

        if response.status_code != 200:
            raise RuntimeError(
                f"IAM authentication failed "
                f"HTTP {response.status_code}"
            )

        data = response.json()

        self.token = data["access_token"]

        self.token_expiry = (
            time.time()
            + int(data.get("expires_in", 3600))
            - 60
        )

        return self.token


    def chat(self, message, system_prompt=None):

        token = self.authenticate()

        messages = []

        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })

        messages.append({
            "role": "user",
            "content": message
        })

        payload = {
            "model_id": self.model_id,
            "project_id": self.project_id,
            "messages": messages,
            "max_tokens": 300,
            "temperature": 0.1
        }

        start = time.perf_counter()

        response = httpx.post(
            f"{self.url}/ml/v1/text/chat",
            params={"version": "2025-02-11"},
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "Accept": "application/json"
            },
            json=payload,
            timeout=60
        )

        latency = round(
            (time.perf_counter() - start) * 1000,
            2
        )

        if response.status_code != 200:
            raise RuntimeError(
                f"Model inference failed "
                f"HTTP {response.status_code}"
            )

        data = response.json()

        content = data["choices"][0]["message"]["content"]

        if not content or not content.strip():
            raise RuntimeError("Empty model response")

        return {
            "response": content.strip(),
            "model": self.model_id,
            "latency_ms": latency,
            "usage": data.get("usage", {})
        }
