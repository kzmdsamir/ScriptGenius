import os
import httpx
import numpy as np
from typing import Optional, Any


class OllamaService:
    def __init__(self):
        self.base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.embed_model = "nomic-embed-text"
        self.chat_model = "qwen3:8b"

    async def generate_embedding(self, text: str) -> list[float]:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/api/embeddings",
                json={"model": self.embed_model, "prompt": text},
                timeout=120.0,
            )
            response.raise_for_status()
            data = response.json()
            return data["embedding"]

    def cosine_similarity(self, vec1: list[float], vec2: list[float]) -> float:
        v1 = [float(x) for x in vec1]
        v2 = [float(x) for x in vec2]
        vec1_arr = np.array(v1, dtype=np.float64)
        vec2_arr = np.array(v2, dtype=np.float64)
        dot_product = float(np.dot(vec1_arr, vec2_arr))
        norm1 = float(np.linalg.norm(vec1_arr))
        norm2 = float(np.linalg.norm(vec2_arr))
        return dot_product / (norm1 * norm2) if (norm1 * norm2) > 0 else 0.0

    async def find_similar_scripts(
        self, query_embedding: list[float], scripts: list[dict], top_k: int = 5
    ) -> list[dict]:
        similarities = []
        for script in scripts:
            if script.get("embedding"):
                sim = self.cosine_similarity(query_embedding, script["embedding"])
                similarities.append(
                    {
                        "id": str(script["id"]),
                        "title": script["title"],
                        "hook": script.get("hook"),
                        "category": script.get("category", "Other"),
                        "performance_score": script.get("performance_score", 0),
                        "views": script.get("views", 0),
                        "engagement_rate": script.get("engagement_rate", 0),
                        "similarity": sim,
                    }
                )
        
        similarities.sort(key=lambda x: x["similarity"], reverse=True)
        return similarities[:top_k]

    async def generate_suggestions(
        self, query: str, similar_scripts: list[dict]
    ) -> str:
        if not similar_scripts:
            return "No similar scripts found in the database. Please add more high-performing scripts to get suggestions."

        context = "\n\n".join([
            f"Script {i+1} (Score: {s['performance_score']}, Views: {s['views']}):\nHook: {s.get('hook', 'N/A')}\nContent: {s.get('content', 'N/A')[:500]}..."
            for i, s in enumerate(similar_scripts)
        ])

        prompt = f"""You are a professional video script coach. Analyze the following script and provide improvement suggestions based on similar high-performing scripts.

Your new script:
{query}

Similar high-performing scripts from your database:
{context}

Please provide specific, actionable suggestions to improve this script. Focus on:
1. The hook/opening - how to make it more engaging
2. Structure and flow
3. Pacing and hook retention
4. Call-to-action elements

Provide your suggestions in a clear, bulleted format."""

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.chat_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "stream": False,
                },
                timeout=180.0,
            )
        response.raise_for_status()
        data = response.json()
        return data["message"]["content"]

    async def rewrite_with_rag(
        self, query: str, similar_scripts: list[dict]
    ) -> str:
        """RAG-based script rewriting using best-performing scripts as reference"""
        if not similar_scripts:
            return "No similar scripts found in the database. Please add more high-performing scripts to rewrite your script."

        # Get the best performing script as primary reference
        best_script = similar_scripts[0]
        
        context = "\n\n".join([
            f"Reference Script {i+1} - '{s['title']}' (Score: {s['performance_score']}, {s['views']:,} views):\n---HOOK---\n{s.get('hook', 'N/A')}\n---FULL SCRIPT---\n{s.get('content', 'N/A')[:800]}..."
            for i, s in enumerate(similar_scripts)
        ])

        prompt = f"""You are an expert viral video script writer. Rewrite the user's script to match the style, structure, and engagement patterns of high-performing viral videos.

The BEST performing reference script (Score: {best_script['performance_score']}, {best_script['views']:,} views) has this hook:
{best_script.get('hook', 'N/A')}

Reference scripts from your viral database:
{context}

---

USER'S ORIGINAL SCRIPT:
{query}

---

TASK:
Analyze the user's script and rewrite it to capture the VIRAL ELEMENTS from the reference scripts while keeping the user's core message. Apply these techniques:

1. **HOOK**: Create a curiosity gap or shocking statement in the first 3 seconds
2. **STRUCTURE**: Use the proven viral structure from references
3. **PACING**: Short sentences, high energy, emotional triggers
4. **CTA**: Strong call-to-action pattern

Provide ONLY the rewritten script with NO explanations or additional text. Keep it conversational and natural."""

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.chat_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "stream": False,
                },
                timeout=180.0,
            )
            response.raise_for_status()
            data = response.json()
            return data["message"]["content"]
