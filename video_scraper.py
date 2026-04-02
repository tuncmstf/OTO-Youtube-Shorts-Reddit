import os
import requests
from config import PEXELS_API_KEY, TEMP_DIR

def download_background_videos(keywords, duration_needed_sec):
    """
    Pexels API'sini kullanarak 'keywords' listesiyle dikey (portrait) videoları arar.
    Toplam süresi 'duration_needed_sec' değerine ulaşana kadar videoları indirir.
    Bulunamayan kelimelerin süresi diğer kelimelere devredilir (fallback).
    """
    if PEXELS_API_KEY == "YOUR_PEXELS_API_KEY" or not PEXELS_API_KEY:
        print("HATA: Lütfen config.py dosyasına geçerli bir PEXELS_API_KEY girin.")
        return []

    # Eger tek kelime gelmisse listeye cevir
    if isinstance(keywords, str):
        keywords = [keywords]
        
    if not keywords:
        keywords = ["dark mystery"]

    print(f"\nPexels'te şu kelimeler sıralı aranarak {duration_needed_sec} saniyelik görselleştirme yaratılıyor: {keywords}")
    
    downloaded_files = []
    total_duration = 0
    video_count = 1
    
    target_duration = duration_needed_sec * 1.2 # %20 pay
    time_per_keyword = target_duration / len(keywords)

    headers = {"Authorization": PEXELS_API_KEY}

    for i, kw in enumerate(keywords):
        if total_duration >= target_duration:
            break
            
        print(f"\n> Aranıyor: '{kw}'")
        url = f"https://api.pexels.com/videos/search?query={kw}&orientation=portrait&per_page=15"
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            data = response.json()
        except Exception as e:
            print(f"Pexels API hatası ({kw}): {e}")
            continue

        if not data.get("videos"):
            print(f"'{kw}' kelimesine uygun video bulunamadı. Telafi ediliyor...")
            continue
            
        is_last = (i == len(keywords) - 1)
        current_kw_target = total_duration + time_per_keyword
        if is_last:
            current_kw_target = target_duration
            
        for video in data["videos"]:
            if total_duration >= current_kw_target and not is_last:
                break 
            if total_duration >= target_duration:
                break 
                
            best_link = None
            for file in video["video_files"]:
                if file["quality"] == "hd" or file["quality"] == "uhd":
                    best_link = file["link"]
                    break
            
            if not best_link and video["video_files"]:
                best_link = video["video_files"][0]["link"]

            if not best_link:
                continue
            
            filepath = os.path.join(TEMP_DIR, f"bg_video_{video_count}.mp4")
            print(f"   + İndirildi: bg_video_{video_count}.mp4 ({video['duration']}sn) - [{kw}]")
            
            try:
                vid_resp = requests.get(best_link, stream=True)
                with open(filepath, 'wb') as f:
                    for chunk in vid_resp.iter_content(chunk_size=1024*1024):
                        if chunk:
                            f.write(chunk)
                
                downloaded_files.append(filepath)
                total_duration += video["duration"]
                video_count += 1
            except Exception as e:
                print(f"   Video indirme hatası: {e}")

    print(f"\nToplam {len(downloaded_files)} adet atmosferik video indirildi! (Süre: {total_duration} sn)")
    return downloaded_files

if __name__ == "__main__":
    # Test (API Key yoksa çalışmaz)
    download_background_videos("dark rainy city", 30)
