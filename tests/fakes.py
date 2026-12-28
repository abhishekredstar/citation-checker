"""A stand-in for GeminiClient, so tests need no key and no network."""

from app.gemini_client import Usage

VOCAB = ["refund", "battery", "price", "warranty", "berlin", "rain"]


class FakeLLM:
    def __init__(self, json_replies=None):
        # {SchemaClass: object | Exception | callable(prompt) -> object}
        self.json_replies = json_replies or {}
        self.json_prompts: list[str] = []
        self.embedded: list[str] = []

    async def generate_json(self, prompt, system, schema):
        self.json_prompts.append(prompt)
        reply = self.json_replies[schema]
        if callable(reply):
            reply = reply(prompt)
        if isinstance(reply, Exception):
            raise reply
        return reply, Usage(input_tokens=100, output_tokens=10)

    async def generate_text(self, prompt, system):
        raise NotImplementedError

    async def embed(self, texts):
        """Bag-of-words vectors: texts sharing a vocabulary word are similar."""
        self.embedded.extend(texts)
        vectors = [[float(t.lower().count(w)) + 0.01 for w in VOCAB] for t in texts]
        return vectors, Usage(embedding_tokens=len(texts))
