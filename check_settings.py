from config.settings import get_settings

settings = get_settings()

print("Application:", settings.app_name)
print("Provider:", settings.llm_provider)
print("Model:", settings.groq_model if settings.llm_provider == "groq" else settings.ollama_model)
print("Temperature:", settings.temperature)
print("Max iterations:", settings.max_iterations)
print("Max searches:", settings.max_searches)
print("Max extractions:", settings.max_extractions)

print("Tavily configured:", bool(settings.tavily_api_key))
print("Groq configured:", bool(settings.groq_api_key))