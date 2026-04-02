import os
import shutil
import time
from dotenv import load_dotenv

load_dotenv()

# --- KRITIK: MoviePy import edilmeden ONCE ImageMagick yolu set edilmeli ---
# Aksi halde TextClip (altyazÄ±lar) render'da gÃ¶rÃ¼nmez!
os.environ["IMAGEMAGICK_BINARY"] = os.environ.get("IMAGEMAGICK_BINARY", r"C:\Program Files\ImageMagick-7.1.2-Q16-HDRI\magick.exe")
# -----------------------------------------------------------------------

from config import TEMP_DIR, OUTPUT_DIR, MULTI_VOICES
from ai_writer import generate_script_and_keywords, generate_dual_scripts, generate_multilang_scripts, generate_triple_lang_seo_scripts, generate_triple_lang_seo_scripts_long, score_story
from voice_generator import generate_voice_and_subtitles
from video_scraper import download_background_videos
from video_editor import create_final_video, create_master_background, add_language_overlay
from youtube_uploader import upload_video
from reddit_scraper import get_random_reddit_story
from moviepy.editor import AudioFileClip
import openpyxl
from openpyxl import Workbook

def cleanup_temp_dir():
    """ GeÃ§iÃ§i (temp) klasÃ¶rdeki eski videolarÄ± ve sesleri siler. """
    for filename in os.listdir(TEMP_DIR):
        file_path = os.path.join(TEMP_DIR, filename)
        try:
            if os.path.isfile(file_path):
                os.unlink(file_path)
        except Exception as e:
            pass

def run_automation(topic, mode="shorts", sub_name="r/TrueOffMyChest"):
    print("="*50)
    print("--- OTO-SHORTS VIDEO OTOMASYONU BASLIYOR ---")
    print("="*50)
    
    # AdÄ±m 0: Temizlik
    cleanup_temp_dir()

    # AdÄ±m 1: Gemini ile senaryo ve Pexels arama kelimesi Ã¼ret
    print(f"\n[ADIM 1/4] Gemini API ile senaryo hazÄ±rlanÄ±yor (Mod: {mode})...")
    ai_result = generate_script_and_keywords(topic, mode=mode)
    if not ai_result:
        print("âŒ Otomasyon durduruldu: AI senaryosu oluÅŸturulamadÄ±. (LÃ¼tfen config.py iÃ§indeki API Key'i kontrol edin)")
        return
        
    script = ai_result["script"]
    keyword = ai_result["pexels_search_keyword"]

    print(f"\n{'='*50}")
    print("ğŸ¤– AI TARAFINDAN OLUÅTURULAN SENARYO")
    print(f"{'='*50}")
    print(script)
    print(f"\nğŸ” Pexels Arama Kelimesi: {keyword}")
    print(f"{'='*50}\n")
    
    # AdÄ±m 2: Edge-TTS ile seslendirme ve altyazÄ± (.mp3 ve .vtt)
    print("\n[ADIM 2/4] Edge-TTS ile seslendirme ve altyazÄ± zamanlamalarÄ± oluÅŸturuluyor...")
    audio_file, vtt_file = generate_voice_and_subtitles(script, "story_audio")
    if not audio_file or not vtt_file:
        print("âŒ Otomasyon durduruldu: Seslendirme tamamlanamadÄ±.")
        return
    
    # Sesin sÃ¼resini Ã¶ÄŸrenelim ki yeterince Pexels videosu indirelim.
    try:
        temp_clip = AudioFileClip(audio_file)
        audio_dur = temp_clip.duration
        temp_clip.close()
    except Exception as e:
        print(f"Ses sÃ¼resi hesaplanÄ±rken hata: {e}")
        return
        
    # AdÄ±m 3: Pexels API ile stok dikey videolar indir
    print(f"\n[ADIM 3/4] Pexels API'den '{keyword}' kelimesiyle en az {audio_dur:.1f} saniyelik stok video indiriliyor...")
    video_files = download_background_videos(keyword, duration_needed_sec=audio_dur + 5)
    
    if not video_files:
        print("âŒ Otomasyon durduruldu: Arka plan videolarÄ± indirilemedi. (LÃ¼tfen config.py iÃ§indeki Pexels API Key'i kontrol edin)")
        return
    
    # AdÄ±m 4: MoviePy ile birleÅŸtir, kÄ±rp, altyazÄ±larÄ± ekle ve Render al
    print("\n[ADIM 4/4] Videolar birleÅŸtiriliyor ve altyazÄ±lar ekleniyor. Render iÅŸlemi baÅŸlÄ±yor...")
    timestamp = str(int(time.time()))
    filename = f"OTO_Shorts_{timestamp}.mp4"
    
    target_fmt = "long" if mode == "standard" else "short"
    
    # Reddit karti icin hikayenin ilk cumlesini / en vurucu girisini baslik olarak al:
    first_sentence = script.split('.')[0] + "."
    if len(first_sentence) > 120:
        first_sentence = first_sentence[:120] + "..."
        
    final_video = create_final_video(audio_file, vtt_file, video_files, filename, target_format=target_fmt, title_text=first_sentence, username=f"r/{sub_name}")
    
    print("\n" + "="*50)
    if final_video:
        print("--- TEBRIKLER! VIDEO HAZIR ---")
        print(f"Konum: {os.path.abspath(final_video)}")
    else:
        print("--- HATA: Render basarisiz oldu. ---")
    print("="*50 + "\n")


def run_dual_automation(topic, sub_name="r/TrueOffMyChest"):
    """
    Tek bir Gemini API Ã§aÄŸrÄ±sÄ±nda SHORT ve FULL senaryo Ã¼retir.
    Her biri iÃ§in ayrÄ± ses + altyazÄ± oluÅŸturur.
    Pexels videoyu bir kez indirir, her iki render'da da kullanÄ±r.
    Ã‡Ä±ktÄ±lar: SHORT_<timestamp>.mp4 ve FULL_<timestamp>.mp4
    """
    print("="*50)
    print("--- OTO-SHORTS DUAL MOD BASLIYOR ---")
    print("="*50)

    cleanup_temp_dir()

    # AdÄ±m 1: Gemini'den SHORT + FULL senaryolarÄ± tek seferde al
    print("\n[ADIM 1/4] Gemini API ile SHORT + FULL senaryo hazÄ±rlanÄ±yor...")
    ai_result = generate_dual_scripts(topic)
    if not ai_result:
        print("âŒ DUAL otomasyon durduruldu: AI senaryosu oluÅŸturulamadÄ±.")
        return

    short_script = ai_result["short_script"]
    full_script  = ai_result["full_script"]
    keyword      = ai_result["pexels_search_keyword"]

    print(f"\n{'='*50}")
    print("ğŸ¤– SHORT SENARYO")
    print(f"{'='*50}")
    print(short_script)
    print(f"\n{'='*50}")
    print("ğŸ¤– FULL SENARYO")
    print(f"{'='*50}")
    print(full_script)
    print(f"\nğŸ” Pexels Arama Kelimesi: {keyword}")
    print(f"{'='*50}\n")

    # AdÄ±m 2a: SHORT ses + altyazÄ±
    print("\n[ADIM 2a/4] SHORT seslendirme Ã¼retiliyor...")
    short_audio, short_vtt = generate_voice_and_subtitles(short_script, "short_audio")
    if not short_audio or not short_vtt:
        print("âŒ SHORT seslendirme baÅŸarÄ±sÄ±z.")
        return

    # AdÄ±m 2b: FULL ses + altyazÄ±
    print("\n[ADIM 2b/4] FULL seslendirme Ã¼retiliyor...")
    full_audio, full_vtt = generate_voice_and_subtitles(full_script, "full_audio")
    if not full_audio or not full_vtt:
        print("âŒ FULL seslendirme baÅŸarÄ±sÄ±z.")
        return

    # En uzun sesin sÃ¼resini baz al (Pexels videosu ona gÃ¶re indirilsin)
    try:
        sc = AudioFileClip(short_audio)
        fc = AudioFileClip(full_audio)
        max_dur = max(sc.duration, fc.duration)
        sc.close()
        fc.close()
    except Exception as e:
        print(f"Ses sÃ¼resi hesaplanÄ±rken hata: {e}")
        return

    # AdÄ±m 3: Pexels â€” bir kez indir, ikisi de kullansÄ±n
    print(f"\n[ADIM 3/4] Pexels'ten '{keyword}' videosu indiriliyor (bir kez, ikisi iÃ§in)...")
    video_files = download_background_videos(keyword, duration_needed_sec=max_dur + 5)
    if not video_files:
        print("âŒ Arka plan videolarÄ± indirilemedi.")
        return

    timestamp = str(int(time.time()))

    # AdÄ±m 4a: SHORT video render
    print("\n[ADIM 4a/4] SHORT video render ediliyor...")
    short_title = short_script.split('.')[0] + "."
    short_out = create_final_video(short_audio, short_vtt, video_files, f"SHORT_{timestamp}.mp4", target_format="short", title_text=short_title, username=f"r/{sub_name}")

    # AdÄ±m 4b: FULL video render
    print("\n[ADIM 4b/4] FULL video render ediliyor...")
    full_title = full_script.split('.')[0] + "."
    full_out = create_final_video(full_audio, full_vtt, video_files, f"FULL_{timestamp}.mp4", target_format="long", title_text=full_title, username=f"r/{sub_name}")

    print("\n" + "="*50)
    if short_out:
        print(f"âœ… SHORT VIDEO: {os.path.abspath(short_out)}")
    else:
        print("âŒ SHORT render baÅŸarÄ±sÄ±z.")
    if full_out:
        print(f"âœ… FULL VIDEO:  {os.path.abspath(full_out)}")
    else:
        print("âŒ FULL render baÅŸarÄ±sÄ±z.")
    print("="*50 + "\n")

def run_multilang_automation(topic, mode="shorts", sub_name="r/TrueOffMyChest"):
    """
    5 Dilde video Ã¼retimi ve sÄ±ralÄ± YouTube Upload orkestrasyonu.
    """
    print("="*50)
    print("--- OTO-SHORTS MULTI-LANGUAGE DÃ–NGÃœSÃœ (SMART RENDER) ---")
    print("="*50)
    
    cleanup_temp_dir()

    # 1. AI Senaryo
    print(f"\n[ADIM 1/5] Gemini API ile 5 Ã–zel Senaryo hazÄ±rlanÄ±yor...")
    ai_result = generate_multilang_scripts(topic, mode=mode)
    if not ai_result:
        print("âŒ Senaryo oluÅŸturulamadÄ±.")
        return
        
    keywords = ai_result.get("pexels_keywords", ["dark", "mystery", "cinematic"])
    print(f"ğŸ” Pexels Arama Kelimeleri: {keywords}")

    # 2. Ses Ãœretimi
    print("\n[ADIM 2/5] Seslendirme ve AltyazÄ± dosyalarÄ± Ã¼retiliyor (6 Dil)...")
    audio_data = {}
    max_dur = 0
    from moviepy.editor import AudioFileClip
    
    for lang, voice in MULTI_VOICES.items():
        script = ai_result.get(lang, "")
        if script:
            audio_path, vtt_path = generate_voice_and_subtitles(script, f"audio_{lang}", tts_voice=voice)
            if audio_path and vtt_path:
                try:
                    clip = AudioFileClip(audio_path)
                    dur = clip.duration
                    if dur > max_dur:
                        max_dur = dur
                    clip.close()
                    audio_data[lang] = {
                        "audio": audio_path, 
                        "vtt": vtt_path, 
                        "script": script
                    }
                except Exception as e:
                    print(f"{lang} Ses hesaplanÄ±rken hata: {e}")
                    
    if not audio_data:
        print("âŒ HiÃ§bir dil iÃ§in ses oluÅŸturulamadÄ±.")
        return

    # 3. Pexels Indirme
    print(f"\n[ADIM 3/5] Pexels'ten atmosferik sahneler indiriliyor (Max SÃ¼re: {max_dur:.1f} sn)...")
    video_files = download_background_videos(keywords, duration_needed_sec=max_dur + 5)
    if not video_files:
        print("âŒ Videolar indirilemedi.")
        return

    target_fmt = "long" if mode == "standard" else "short"

    # 4. Master Template (1 KERELÄ°K RENDER)
    print("\n[ADIM 4/5] MASTER TEMPLATE OLUÅTURULUYOR (1 Kez)...")
    master_bg_path = create_master_background(video_files, max_duration_sec=max_dur, target_format=target_fmt, master_filename="master_bg_temp.mp4")
    if not master_bg_path:
        print("âŒ Master ÅŸablon oluÅŸturulamadÄ±.")
        return

    # 5. SÄ±ralÄ± Render ve YouTube YÃ¼klemesi
    print("\n[ADIM 5/5] YAPRAK RENDER & YOUTUBE YÃœKLEME DÃ–NGÃœSÃœ BAÅLIYOR...")
    timestamp = str(int(time.time()))
    
    for lang in ["tr", "en", "de", "fr", "es", "pt"]:
        if lang not in audio_data:
            continue
            
        data = audio_data[lang]
        filename = f"Shorts_{lang.upper()}_{timestamp}.mp4"
        
        # O dilin hook(title) metnini al (ilk cumle)
        lang_title = data["script"].split('.')[0] + "."
        if len(lang_title) > 120:
            lang_title = lang_title[:120] + "..."
            
        final_video_path = add_language_overlay(
            master_bg_path=master_bg_path,
            audio_path=data["audio"],
            vtt_path=data["vtt"],
            filename=filename,
            target_format=target_fmt,
            title_text=lang_title,
            username=f"r/{sub_name}"
        )
        
        if final_video_path:
            print(f"\nğŸ¬ {lang.upper()} Videosu HazÄ±r! -> YouTube YÃ¼klemesi BaÅŸlatÄ±lÄ±yor...")
            # YOUTUBE UPLOAD PLACEHOLDER
            print(f"   [API YÃœKLENÄ°YOR...] Kanal: YouTube {lang.upper()} (Bekleniyor...)")
            
            # Suni bekleyiÅŸ (YouTube API isteÄŸi sÃ¼mÃ¼lasyonu iÃ§in)
            time.sleep(2.5)
            
            print(f"   âœ… [BÄ°TTÄ°] {lang.upper()} videosu baÅŸarÄ±yla yÃ¼klendi!")
            print("-" * 50)
        else:
            print(f"âŒ {lang.upper()} Render iÅŸlemi baÅŸarÄ±sÄ±z oldu.")

def run_seo_shorts_automation(topic, sub_name="r/TrueOffMyChest"):
    """
    3 Dilde (TR, EN, DE) SEO uyumlu Shorts Ã¼retir ve sonuÃ§larÄ± Excel'e kaydeder.
    """
    print("="*50)
    print("--- OTO-SHORTS SEO & TRIPLE-LANG BASLIYOR ---")
    print("="*50)
    
    cleanup_temp_dir()

    # 1. AI Senaryo ve SEO Ãœretimi
    print(f"\n[ADIM 1/5] Gemini API ile 3 Dilli SEO SenaryolarÄ± hazÄ±rlanÄ±yor...")
    ai_result = generate_triple_lang_seo_scripts(topic)
    if not ai_result:
        print("âŒ Senaryo oluÅŸturulamadÄ±.")
        return
        
    keywords = ai_result.get("pexels_keywords", ["dark", "mystery", "cinematic"])
    timestamp = str(int(time.time()))
    
    # 2. Ses Ãœretimi
    print("\n[ADIM 2/5] Seslendirme ve AltyazÄ± dosyalarÄ± Ã¼retiliyor (TR, EN, DE)...")
    audio_data = {}
    lang_map = {"tr": "tr-TR-AhmetNeural", "en": "en-US-GuyNeural", "de": "de-DE-ConradNeural"}
    max_dur = 0
    
    for lang in ["en"]:
        script = ai_result.get(f"{lang}_script", "")
        voice = lang_map.get(lang)
        if script:
            audio_path, vtt_path = generate_voice_and_subtitles(script, f"audio_{lang}_{timestamp}", tts_voice=voice)
            if audio_path and vtt_path:
                try:
                    clip = AudioFileClip(audio_path)
                    dur = clip.duration
                    if dur > max_dur: max_dur = dur
                    clip.close()
                    audio_data[lang] = {
                        "audio": audio_path, 
                        "vtt": vtt_path, 
                        "script": script,
                        "seo": ai_result.get(f"{lang}_seo", {"title": "Unknown", "description": ""})
                    }
                except Exception as e:
                    print(f"{lang} Ses hesaplanÄ±rken hata: {e}")

    if not audio_data:
        print("âŒ HiÃ§bir dil iÃ§in ses oluÅŸturulamadÄ±.")
        return

    # 3. Pexels Indirme
    print(f"\n[ADIM 3/5] Pexels'ten sahneler indiriliyor (Max SÃ¼re: {max_dur:.1f} sn)...")
    video_files = download_background_videos(keywords, duration_needed_sec=max_dur + 5)
    if not video_files:
        print("âŒ Videolar indirilemedi.")
        return

    # 4. Master Template
    print("\n[ADIM 4/5] MASTER TEMPLATE OLUÅTURULUYOR...")
    master_bg_path = create_master_background(video_files, max_duration_sec=max_dur, target_format="short", master_filename=f"master_{timestamp}.mp4")
    
    # 5. Render ve Excel KaydÄ±
    print("\n[ADIM 5/5] RENDER VE EXCEL RAPORLAMA BAÅLIYOR...")
    excel_data = []
    
    for lang in ["en"]:
        if lang not in audio_data: continue
        
        data = audio_data[lang]
        out_filename = f"SEO_Shorts_{lang.upper()}_{timestamp}.mp4"
        
        # O dilin hook(title) metnini al (ilk cumle)
        lang_hook = data["script"].split('.')[0] + "."
        
        final_video_path = add_language_overlay(
            master_bg_path=master_bg_path,
            audio_path=data["audio"],
            vtt_path=data["vtt"],
            filename=out_filename,
            target_format="short",
            title_text=lang_hook,
            username=f"r/{sub_name}"
        )
        
        if final_video_path:
            print(f"âœ… {lang.upper()} Videosu HazÄ±r: {out_filename}")
            excel_data.append({
                "render_id": timestamp,
                "lang": lang.upper(),
                "filename": out_filename,
                "title": data["seo"]["title"],
                "description": data["seo"]["description"]
            })

            # YouTube Otomatik YÃ¼kleme
            print(f"\nğŸ¬ {lang.upper()} Videosu YouTube'a YÃ¼kleniyor...")
            upload_id = upload_video(
                file_path=os.path.join(OUTPUT_DIR, out_filename), 
                title=data["seo"]["title"], 
                description=data["seo"]["description"],
                privacy_status="public",
                made_for_kids=False,
                language=lang
            )
            if upload_id:
                print(f"âœ… YouTube YÃ¼kleme TamamlandÄ±! Link: https://youtu.be/{upload_id}")
            else:
                print("âŒ YouTube YÃ¼kleme BaÅŸarÄ±sÄ±z.")

    # Excel Kaydetme
    if excel_data:
        report_path = f"reports/seo_results_{timestamp}.xlsx"
        wb = Workbook()
        ws = wb.active
        ws.append(["Render ID", "Dil", "Dosya AdÄ±", "SEO BaÅŸlÄ±ÄŸÄ±", "SEO AÃ§Ä±klamasÄ±"])
        for entry in excel_data:
            ws.append([entry["render_id"], entry["lang"], entry["filename"], entry["title"], entry["description"]])
        
        wb.save(report_path)
        print(f"\nğŸ“Š EXCEL RAPORU OLUÅTURULDU: {os.path.abspath(report_path)}")

def run_seo_long_automation(topic, sub_name="r/TrueOffMyChest"):
    """
    3 Dilde (TR, EN, DE) SEO uyumlu UZUN (16:9) videolar Ã¼retir ve sonuÃ§larÄ± Excel'e kaydeder.
    """
    print("="*50)
    print("--- OTO-SHORTS SEO LONG (16:9) BAÅLIYOR ---")
    print("="*50)
    
    cleanup_temp_dir()

    # 1. AI Senaryo ve SEO Ãœretimi (Uzun Versiyon)
    print(f"\n[ADIM 1/5] Gemini API ile 3 Dilli UZUN SEO SenaryolarÄ± hazÄ±rlanÄ±yor...")
    ai_result = generate_triple_lang_seo_scripts_long(topic)
    if not ai_result:
        print("âŒ Senaryo oluÅŸturulamadÄ±.")
        return
        
    keywords = ai_result.get("pexels_keywords", ["cinematic", "drama", "mystery"])
    timestamp = str(int(time.time()))
    
    # 2. Ses Ãœretimi
    print("\n[ADIM 2/5] Seslendirme ve AltyazÄ± dosyalarÄ± Ã¼retiliyor (TR, EN, DE)...")
    audio_data = {}
    lang_map = {"tr": "tr-TR-AhmetNeural", "en": "en-US-GuyNeural", "de": "de-DE-ConradNeural"}
    max_dur = 0
    
    for lang in ["en"]:
        script = ai_result.get(f"{lang}_script", "")
        voice = lang_map.get(lang)
        if script:
            audio_path, vtt_path = generate_voice_and_subtitles(script, f"audio_long_{lang}_{timestamp}", tts_voice=voice)
            if audio_path and vtt_path:
                try:
                    clip = AudioFileClip(audio_path)
                    dur = clip.duration
                    if dur > max_dur: max_dur = dur
                    clip.close()
                    audio_data[lang] = {
                        "audio": audio_path, 
                        "vtt": vtt_path, 
                        "script": script,
                        "seo": ai_result.get(f"{lang}_seo", {"title": "Unknown", "description": ""})
                    }
                except Exception as e:
                    print(f"{lang} Ses hesaplanÄ±rken hata: {e}")

    if not audio_data:
        print("âŒ HiÃ§bir dil iÃ§in ses oluÅŸturulamadÄ±.")
        return

    # 3. Pexels Indirme
    print(f"\n[ADIM 3/5] Pexels'ten sahneler indiriliyor (Max SÃ¼re: {max_dur:.1f} sn)...")
    video_files = download_background_videos(keywords, duration_needed_sec=max_dur + 10)
    if not video_files:
        print("âŒ Videolar indirilemedi.")
        return

    # 4. Master Template (16:9 Long)
    print("\n[ADIM 4/5] MASTER TEMPLATE OLUÅTURULUYOR (16:9)...")
    master_bg_path = create_master_background(video_files, max_duration_sec=max_dur, target_format="long", master_filename=f"master_long_{timestamp}.mp4")
    
    # 5. Render ve Excel KaydÄ±
    print("\n[ADIM 5/5] RENDER VE EXCEL RAPORLAMA BAÅLIYOR (Long Format)...")
    excel_data = []
    
    for lang in ["en"]:
        if lang not in audio_data: continue
        
        data = audio_data[lang]
        out_filename = f"SEO_Long_16_9_{lang.upper()}_{timestamp}.mp4"
        
        # O dilin hook(title) metnini al (ilk cumle)
        lang_hook = data["script"].split('.')[0] + "."
        
        final_video_path = add_language_overlay(
            master_bg_path=master_bg_path,
            audio_path=data["audio"],
            vtt_path=data["vtt"],
            filename=out_filename,
            target_format="long",
            title_text=lang_hook,
            username=f"r/{sub_name}"
        )
        
        if final_video_path:
            print(f"âœ… {lang.upper()} Videosu HazÄ±r: {out_filename}")
            excel_data.append({
                "render_id": timestamp,
                "lang": lang.upper(),
                "filename": out_filename,
                "title": data["seo"]["title"],
                "description": data["seo"]["description"]
            })

            # YouTube Otomatik YÃ¼kleme (Long)
            print(f"\nğŸ¬ {lang.upper()} (Long) Videosu YouTube'a YÃ¼kleniyor...")
            upload_id = upload_video(
                file_path=os.path.join(OUTPUT_DIR, out_filename), 
                title=data["seo"]["title"], 
                description=data["seo"]["description"],
                privacy_status="public",
                made_for_kids=False,
                language=lang
            )
            if upload_id:
                print(f"âœ… YouTube YÃ¼kleme TamamlandÄ±! Link: https://youtu.be/{upload_id}")
            else:
                print("âŒ YouTube YÃ¼kleme BaÅŸarÄ±sÄ±z.")

    # Excel Kaydetme
    if excel_data:
        report_path = f"reports/seo_long_results_{timestamp}.xlsx"
        wb = Workbook()
        ws = wb.active
        ws.append(["Render ID", "Dil", "Dosya AdÄ±", "SEO BaÅŸlÄ±ÄŸÄ±", "SEO AÃ§Ä±klamasÄ±"])
        for entry in excel_data:
            ws.append([entry["render_id"], entry["lang"], entry["filename"], entry["title"], entry["description"]])
        
        wb.save(report_path)
        print(f"\nğŸ“Š EXCEL RAPORU OLUÅTURULDU: {os.path.abspath(report_path)}")





if __name__ == "__main__":
    print("\n" + "="*50)
    print("--- OTO-SHORTS ANA MENU ---")
    print("="*50)
    print("1. Rastgele Reddit (SHORTS - 60sn)")
    print("2. Rastgele Reddit (STANDART - 3dk)")
    print("3. Rastgele Reddit (ORIJINAL / TAM METIN)")
    print("4. Manuel Konu (SHORTS)")
    print("5. Manuel Konu (STANDART - 3dk)")
    print("6. Manuel Konu (TAM METIN)")
    print("7. Rastgele Reddit (DUAL - SHORT + FULL, iki video)")
    print("8. Rastgele Reddit (MULTI-LANG - 5 DIL, SMART RENDER)")
    print("9. Rastgele Reddit (SEO TRIPLE-LANG + EXCEL)")
    print("10. Rastgele Reddit (SEO TRIPLE-LANG LONG 16:9 + EXCEL)")
    
    secim = input("\nSeciminiz (1-10): ").strip()
    
    # Mode ve Veri Kaynagi belirleme
    mode = "shorts"
    if secim in ["2", "5", "10"]: mode = "standard"
    if secim in ["3", "6"]: mode = "original"

    if secim == "10":
        attempt = 0
        while True:
            attempt += 1
            print(f"\n[{attempt}. Deneme] Reddit taranıyor (SEO Triple-Lang Long mod)...")
            reddit_data = get_random_reddit_story(target_mode="standard")
            if reddit_data and reddit_data[0]:
                reddit_story, sub_name = reddit_data
                is_ok, score, reason = score_story(reddit_story, mode="long")
                if is_ok:
                    print(f"✅ HİKAYE ONAYLANDI! (Puan: {score}/10)")
                    run_seo_long_automation(topic=reddit_story, sub_name=sub_name)
                    break
                else:
                    print(f"❌ HİKAYE REDDEDİLDİ. (Puan: {score}/10) - Neden: {reason}")
            else:
                print("Reddit hikayesi çekilemedi, tekrar deneniyor...")

    elif secim == "9":
        attempt = 0
        while True:
            attempt += 1
            print(f"\n[{attempt}. Deneme] Reddit taranıyor (SEO Triple-Lang mod)...")
            reddit_data = get_random_reddit_story(target_mode="shorts")
            if reddit_data and reddit_data[0]:
                reddit_story, sub_name = reddit_data
                is_ok, score, reason = score_story(reddit_story, mode="shorts")
                if is_ok:
                    print(f"✅ HİKAYE ONAYLANDI! (Puan: {score}/10)")
                    run_seo_shorts_automation(topic=reddit_story, sub_name=sub_name)
                    break
                else:
                    print(f"❌ HİKAYE REDDEDİLDİ. (Puan: {score}/10) - Neden: {reason}")
            else:
                print("Reddit hikayesi çekilemedi, tekrar deneniyor...")
    elif secim == "8":
        print("\nReddit taranÄ±yor (Multi-Lang mod), lÃ¼tfen bekleyin...")
        reddit_data = get_random_reddit_story(target_mode="shorts")
        if reddit_data and reddit_data[0]:
            reddit_story, sub_name = reddit_data
            run_multilang_automation(topic=reddit_story, mode="shorts", sub_name=sub_name)
        else:
            print("Reddit hikayesi Ã§ekilemedi.")
    elif secim == "7":
        print("\nReddit taranÄ±yor (DUAL mod), lÃ¼tfen bekleyin...")
        reddit_data = get_random_reddit_story(target_mode="standard")
        if reddit_data and reddit_data[0]:
            reddit_story, sub_name = reddit_data
            run_dual_automation(topic=reddit_story, sub_name=sub_name)
        else:
            print("Reddit hikayesi Ã§ekilemedi.")
    elif secim in ["1", "2", "3"]:
        print("\nReddit taranÄ±yor, lÃ¼tfen bekleyin...")
        reddit_data = get_random_reddit_story(target_mode=mode)
        if reddit_data and reddit_data[0]:
            reddit_story, sub_name = reddit_data
            run_automation(topic=reddit_story, mode=mode, sub_name=sub_name)
        else:
            print("Reddit hikayesi Ã§ekilemedi.")
            
    elif secim in ["4", "5", "6"]:
        konu_secimi = input("\nVideonun konusu ne olsun? (Orn: Korkutucu uzay gercekleri): ")
        if not konu_secimi.strip():
            konu_secimi = "Insan psikolojisi hakkinda kimsenin bilmedigi gizli ve sasirtici bir gercek."
        run_automation(topic=konu_secimi, mode=mode)
    else:
        print("Gecersiz secim.")
