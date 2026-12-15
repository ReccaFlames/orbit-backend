from .ollama import OllamaAdapter


_ollama = OllamaAdapter()


def get_ai() -> OllamaAdapter:
    return _ollama
