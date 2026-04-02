import os
from dotenv import load_dotenv

load_dotenv()

# API Keys (.env dosyasından okunur)
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
PEXELS_API_KEY = os.environ.get("PEXELS_API_KEY", "")

# Video Settings
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920

# TTS Settings
# Use edge-tts --list-voices to see more options
# TR: tr-TR-AhmetNeural, tr-TR-EmelNeural
# EN: en-US-ChristopherNeural, en-US-AriaNeural
TTS_VOICE = "tr-TR-EmelNeural" 

# Paths
OUTPUT_DIR = "output"
TEMP_DIR = "temp"

# Create directories if they don't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(TEMP_DIR, exist_ok=True)
