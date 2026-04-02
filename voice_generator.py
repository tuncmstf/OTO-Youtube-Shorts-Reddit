import os
import subprocess
import string
from config import TTS_VOICE, OUTPUT_DIR, TEMP_DIR

def generate_voice_and_subtitles(text, output_filename="audio", tts_voice=TTS_VOICE):
    """
    Edge-TTS kullanarak bir metni okur, medyayı (.mp3) ve altyazıyı (.vtt) kaydeder.
    Altyazı, editör modülünde ekrana kelime kelime yansıtmayı sağlar.
    """
    if not text or len(text) < 5:
        print("HATA: Okunacak metin çok kısa veya boş.")
        return None, None

    # Virgül, tırnak vb. ara duraksamaları sil; sadece cümle bitişleri (Nokta, Ünlem, Soru İşareti) kalsın
    keep_chars = ".!?"
    remove_chars = "".join(c for c in string.punctuation if c not in keep_chars)
    text = text.translate(str.maketrans('', '', remove_chars))

    mp3_path = os.path.join(TEMP_DIR, f"{output_filename}.mp3")
    vtt_path = os.path.join(TEMP_DIR, f"{output_filename}.vtt")

    print(f"Ses ve altyazı dosyaları oluşturuluyor ({tts_voice})...")
    
    import sys
    command = [
        sys.executable, "-m", "edge_tts",
        "--voice", tts_voice,
        "--text", text,
        "--write-media", mp3_path,
        "--write-subtitles", vtt_path
    ]

    try:
        subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.CalledProcessError as e:
        print(f"Edge-TTS Hatası: {e.stderr.decode('utf-8')}")
        return None, None
    except FileNotFoundError:
        print("Edge-TTS bulunamadı. Lütfen 'pip install edge-tts' ile kurun.")
        return None, None

    if os.path.exists(mp3_path) and os.path.exists(vtt_path):
        print("Ses ve Altyazı dosyaları üretildi!")
        return mp3_path, vtt_path
    else:
        print("Bilinmeyen bir hata oluştu, dosyalar kaydedilemedi.")
        return None, None

if __name__ == "__main__":
    # Test
    mp3, vtt = generate_voice_and_subtitles("Merhaba, karanlık ormana hoş geldin! Bu korkutucu değil mi?", "test_ses")
    if mp3 and vtt:
        print(f"Müzik: {mp3}")
        print(f"Altyazı TIMINGS: {vtt}")
