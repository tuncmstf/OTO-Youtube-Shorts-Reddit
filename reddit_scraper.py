import requests
import random

def get_random_reddit_story(target_mode="shorts"):
    """
    Reddit'in popüler subreddit'lerinden son 24 saatin en iyi hikayelerinden birini çeker.
    target_mode="shorts" -> Yaklaşık 1 - 1.5 dk seslendirmeye uygun (500 - 1500 karakter)
    target_mode="standard" -> 1.5 dk üzeri uzun hikayeler (1500+ karakter)
    """
    subreddits = ["AmItheAsshole", "TrueOffMyChest"]
    target_sub = random.choice(subreddits)
    
    # Reddit .json endpoint'i (Auth gerektirmeden bazen çalışır, User-Agent şarttır)
    url = f"https://www.reddit.com/r/{target_sub}/top/.json?t=day&limit=15"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }

    print(f"Reddit r/{target_sub} sayfasından güncel hikayeler taranıyor...")

    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        posts = data['data']['children']
        if not posts:
            print("HATA: Reddit'ten veri çekilemedi, liste boş.")
            return None
            
        # Sabitlenmiş postları atla
        start_idx = 2 if len(posts) > 2 else 0
        valid_posts = posts[start_idx:]
        
        # Moda göre hikaye filtreleme
        filtered_posts = []
        for p in valid_posts:
            p_data = p['data']
            total_len = len(p_data.get('title', '')) + len(p_data.get('selftext', ''))
            
            if target_mode == "shorts":
                # Yaklaşık 160 kelime = ~1100 karakter (1 - 1.5 dakika)
                if 400 <= total_len <= 1500:
                    filtered_posts.append(p)
            else:
                # Uzun video için destansı hikayeler
                if total_len > 1500:
                    filtered_posts.append(p)
                    
        if not filtered_posts:
            print(f"Uyarı: {target_mode} formatı için ideal uzunlukta hikaye bulunamadı, rastgele seçiliyor.")
            filtered_posts = valid_posts
            
        # Filtrelenmiş hikayeler arasından rastgele birini seç
        selected_post = random.choice(filtered_posts)['data']
        
        title = selected_post.get('title', '')
        content = selected_post.get('selftext', '')
        
        full_story = f"BAŞLIK: {title}\nİÇERİK: {content}"
        
        # Çok ekstrem uzunlukları kırp (AI limite takılmasın)
        if len(full_story) > 6000:
            full_story = full_story[:6000] + "..."
            
        print(f"Başarıyla bir hikaye seçildi: {title[:50]}...")
        print(f"\n{'='*50}")
        print(f"📰 REDDIT HİKAYESİ ({target_sub})")
        print(f"{'='*50}")
        print(f"BAŞLIK: {title}")
        if content.strip():
            preview = content[:500] + ("..." if len(content) > 500 else "")
            print(f"\nİÇERİK ÖNİZLEME:\n{preview}")
        print(f"{'='*50}\n")
        return full_story, target_sub

    except Exception as e:
        print(f"Reddit hatası: {e}")
        return None, None

if __name__ == "__main__":
    # Test
    story, sub = get_random_reddit_story()
    if story:
        print(f"\n--- ÇEKİLEN HİKAYE (r/{sub}) ---\n")
        print(story)
