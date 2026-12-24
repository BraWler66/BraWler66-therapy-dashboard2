"""python -m tools.check_config: check the settings without starting the server. Secret values are not shown."""

from config import BACKEND_DIR, settings, validate_settings

if __name__ == "__main__":
    env_file = BACKEND_DIR / ".env"
    print(f".env file: {env_file} ({'found' if env_file.exists() else 'MISSING'})")
    for name in ("MISTRAL_MODEL_PATH", "EMOTION_MODEL_PATH", "BERT_MODEL_PATH", "T5_MODEL_PATH", "CNN_MODEL_PATH"):
        print(f"{name}: {getattr(settings, name)}")
    errors, warnings = validate_settings()
    for message in errors:
        print(f"ERROR: {message}")
    for message in warnings:
        print(f"WARNING: {message}")
    if not errors:
        print("All model paths are valid.")
