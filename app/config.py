import os


class Config:
    MODEL_PATH = os.environ.get("MODEL_PATH", "/models")
    CONFIG_PATH = os.environ.get("CONFIG_PATH", "/config")
    HF_TOKEN = os.environ.get("HF_TOKEN", "")
    MAX_CONCURRENT = int(os.environ.get("MAX_CONCURRENT", "2"))
    MAX_WORKERS = int(os.environ.get("MAX_WORKERS", "8"))
    WEB_PORT = int(os.environ.get("WEB_PORT", "5555"))
