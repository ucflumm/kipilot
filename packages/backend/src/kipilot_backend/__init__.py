"""
kipilot_backend
~~~~~~~~~~~~~~~~~~~~~
FastAPI application for kipilot.

Provider selection is driven by the PROVIDER environment variable:
  mock   — hardcoded response, no external services required (default)
  openai — uses the OpenAI chat completions API
  ollama — uses a local Ollama instance
"""
