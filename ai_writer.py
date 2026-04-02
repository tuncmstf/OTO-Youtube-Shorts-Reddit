import json
import os
from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel, Field

load_dotenv()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

class ScriptOutput(BaseModel):
    script: str = Field(..., description="Video senaryosu")
    pexels_search_keyword: str = Field(..., description="Arka plan için İngilizce anahtar kelime")

class DualScriptOutput(BaseModel):
    short_script: str = Field(..., description="~60 saniyelik kısa teaser senaryo (150-180 kelime)")
    full_script: str = Field(..., description="Tam hikaye senaryosu (min 300-500 kelime)")
    pexels_search_keyword: str = Field(..., description="Arka plan için İngilizce anahtar kelime")

class MultiLangScriptOutput(BaseModel):
    tr: str = Field(..., description="Turkish translated script")
    en: str = Field(..., description="English summary/script")
    de: str = Field(..., description="German translated script")
    fr: str = Field(..., description="French translated script")
    es: str = Field(..., description="Spanish translated script")
    pt: str = Field(..., description="Portuguese translated script")
    pexels_keywords: list[str] = Field(..., description="1-3 kelimelik 3-5 adet atmosferik İNGİLİZCE sahne kelimesi")

class SEOMetadata(BaseModel):
    title: str = Field(..., description="YouTube SEO optimized title")
    description: str = Field(..., description="YouTube SEO optimized description with hashtags")

class TripleLangSEOScriptOutput(BaseModel):
    tr_script: str = Field(..., description="Turkish script (~1 min)")
    en_script: str = Field(..., description="English script (~1 min)")
    de_script: str = Field(..., description="German script (~1 min)")
    tr_seo: SEOMetadata = Field(..., description="SEO metadata for Turkish video")
    en_seo: SEOMetadata = Field(..., description="SEO metadata for English video")
    de_seo: SEOMetadata = Field(..., description="SEO metadata for German video")
    pexels_keywords: list[str] = Field(..., description="1-3 word atmospheric ENGLISH keywords (3-5 items)")

class StoryScore(BaseModel):
    karar: str = Field(..., description="EVET veya HAYIR")
    skor: int = Field(..., description="1-10 arası puan")
    neden: str = Field(..., description="Kısa açıklama")

def generate_triple_lang_seo_scripts(topic):
    """
    Gemini API kullanarak 3 dilde (TR, EN, DE) senaryo ve her dil için SEO metadata üretir.
    """
    print(f"Gemini API'ye '{topic[:60]}...' konusu ile bağlanılıyor (SEO MULTI-LANG)...")
    client = genai.Client(api_key=GEMINI_API_KEY)

    prompt = (
        f"You are a viral YouTube Shorts storyteller and SEO expert. Generate content for 3 languages (TR, EN, DE) based on this story: '{topic}'\n\n"
        f"RULES FOR ALL LANGUAGES:\n"
        f"1. SCRIPT:\n"
        f"   - Write a ~60 second (130-160 words) high-retention script.\n"
        f"   - Must have a shocking opening and flow naturally.\n\n"
        f"2. SEO TITLE RULES:\n"
        f"   - Max 12 words.\n"
        f"   - Emotional and curiosity-driven.\n"
        f"   - Avoid robotic phrasing and DO NOT use the word 'Reddit' or 'Story #'.\n"
        f"   - Prefer formats like: 'My [person] Did [bad thing]… So I [reaction]' OR '[Situation]… Am I Wrong?'\n\n"
        f"3. SEO DESCRIPTION RULES:\n"
        f"   - 2–3 sentences max.\n"
        f"   - Summarize the situation clearly and end with a soft question.\n"
        f"   - Add max 6 hashtags including: #redditstories #storytime #shorts and niche tags.\n\n"
        f"4. PEXELS KEYWORDS: Provide 3-5 atmospheric ENGLISH keywords for background scenes.\n"
    )

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": TripleLangSEOScriptOutput,
            }
        )

        result = json.loads(response.text)
        print("3 dilli SEO senaryoları başarıyla oluşturuldu!")
        return result

    except Exception as e:
        print(f"Gemini API hatası (Triple SEO): {e}")
        return None

def generate_script_and_keywords(topic, mode="shorts"):
    """
    Gemini API kullanarak senaryo ve Pexels arama kelimesi üretir.
    mode="shorts"   -> ~60 saniyelik optimize edilmiş hikaye.
    mode="standard" -> ~3 dakikalık hikaye.
    mode="original" -> Hikayenin aslına sadık, TTS için temizlenmiş tam metin.
    """
    print(f"Gemini API'ye '{topic[:60]}...' konusu ile bağlanılıyor...")

    client = genai.Client(api_key=GEMINI_API_KEY)

    if mode == "original":
        prompt = (
            "Sen bir Reddit hikayesi anlatıcısısın. Görevin, sana verilen hikayeyi ASLA KISALTMADAN ve içeriğini DEĞİŞTİRMEDEN "
            "sadece seslendirme (TTS) için daha akıcı hale getirmek.\n\n"
            "KURALLAR:\n"
            "1. Hikayenin her detayını koru. Hiçbir şeyi özetleme.\n"
            "2. Sadece imla hatalarını düzelt ve seslendirme sırasında kulağa tuhaf gelecek yerleri (linkler, özel karakterler) ayıkla.\n"
            "3. Metni doğrudan bir anlatıcı gibi düzenle.\n"
            "4. Arka plan için 1 adet İNGİLİZCE anahtar kelime belirle.\n\n"
            f"HİKAYE:\n{topic}"
        )
    elif mode == "standard":
        prompt = (
            "Sen bir YouTube hikaye anlatıcısısın. Görevin, verilen konuyu/hikayeyi yaklaşık 3 DAKİKA sürecek "
            "(450-500 kelime) profesyonel bir video senaryosuna dönüştürmek.\n\n"
            "KURALLAR:\n"
            "1. Hikayeyi aşırı özetleme, detayları ve heyecanı koru.\n"
            "2. Metin uzunluğu tam olarak 450-500 kelime arasında olmalı. Daha kısa olmasın!\n"
            "3. Merak uyandıran bir giriş ve etkileyici bir final ekle.\n"
            "4. Arka plan için 1 adet İNGİLİZCE anahtar kelime belirle.\n\n"
            f"KONU/HİKAYE:\n{topic}"
        )
    else:  # shorts mode
        prompt = (
            "Sen viral olan 'Yüzsüz (Faceless)' YouTube Shorts videoları için senaryo yazarı ve kurgu yönetmenisin. "
            "Verilen konuyu/hikayeyi yaklaşık 1 DAKİKA sürecek (150-180 kelime) vurucu bir senaryoya dönüştür.\n\n"
            "KURALLAR:\n"
            "1. Hikayeyi BASİTLEŞTİRMEDEN sürükleyici bir şekilde yeniden anlat.\n"
            "2. Metin uzunluğu tam olarak 150-180 kelime arasında olmalı.\n"
            "3. İlk cümle ekrana kilitleyecek kadar çarpıcı olmalı.\n"
            "4. Arka plan için 1 adet İNGİLİZCE anahtar kelime belirle.\n\n"
            f"KONU/HİKAYE:\n{topic}"
        )

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": ScriptOutput,
            }
        )

        result = json.loads(response.text)
        print("Senaryo başarıyla oluşturuldu!")
        return result

    except Exception as e:
        print(f"Gemini API hatası: {e}")
        return None

def generate_dual_scripts(topic):
    """
    Tek bir Gemini API çağrısında hem SHORT hem FULL senaryo üretir.
    Döndürür: {"short_script": ..., "full_script": ..., "pexels_search_keyword": ...}
    """
    print(f"Gemini API'ye DUAL mod için bağlanılıyor...")
    client = genai.Client(api_key=GEMINI_API_KEY)

    prompt = (
        "Aşağıdaki Reddit hikayesinden iki ayrı Türkçe senaryo yaz ve bir Pexels anahtar kelimesi üret.\n\n"
        "1) SHORT (150-180 kelime):\n"
        "   - Hikayeyi en gerilimli veya en merak uyandıran noktada KES.\n"
        "   - İlk cümle çarpıcı ve kancalayıcı olmalı.\n"
        "   - Son cümle MUTLAKA şu olsun: 'Peki ne mi oldu? Tam hikaye kanalımızda.'\n\n"
        "2) FULL (minimum 300-500 kelime):\n"
        "   - Hikayeyi baştan sona doğal ve akıcı şekilde anlat.\n"
        "   - Hikaye kısaysa zorla uzatma; bunun yerine 'Bu hikaye sana ne hissettiriyor?' "
        "tarzında doğal ve samimi bir kapanış ekle.\n"
        "   - Merak uyandıran giriş ve etkileyici bir final olsun.\n\n"
        "3) PEXELS arama kelimesi: Hikayeye uygun 1-3 kelimelik İNGİLİZCE anahtar kelime.\n\n"
        f"HİKAYE:\n{topic}"
    )

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": DualScriptOutput,
            }
        )
        result = json.loads(response.text)
        print("İki senaryo başarıyla oluşturuldu!")
        return result
    except Exception as e:
        print(f"Gemini API hatası (DUAL): {e}")
        return None

def generate_multilang_scripts(topic, mode="shorts"):
    """
    Gemini API kullanarak senaryoyu aninda 5 dile cevirir ve Pexels arama kelimesini verir.
    """
    print(f"Gemini API'ye '{topic[:60]}...' konusu ile bağlanılıyor (MULTI-LANG)...")

    client = genai.Client(api_key=GEMINI_API_KEY)
    
    base_prompt = ""
    if mode == "original":
        base_prompt = "Hikayeyi hiç kısaltmadan aslına sadık kalarak tamamen anlat."
    elif mode == "standard":
        base_prompt = "Hikayeyi yaklaşık 3 dakikalık (300-450 sözcük) bir YouTube video senaryosuna dönüştür."
    else:  # shorts mode
        base_prompt = "Hikayeyi 1 dakikalık (120-150 sözcük) viral bir kısa videoya dönüştür. İlk cümle çok çarpıcı olsun."

    prompt = (
        f"Sen çok dilli viral bir faceless video senaryo yazarısın.\n"
        f"GÖREV:\n"
        f"Şu konuyu/hikayeyi baz al: '{topic}'\n"
        f"Format hedefin: {base_prompt}\n\n"
        f"KURALLAR:\n"
        f"1. Aynı senaryoyu 6 ayrı dilde (Türkçe(tr), İngilizce(en), Almanca(de), Fransızca(fr), İspanyolca(es), Portekizce(pt)) yaz.\n"
        f"2. Çeviriler düz makine çevirisi gibi olmasın; doğal, o dilin günlük youtube jargonuyla ve akılda kalıcı olsun.\n"
        f"3. Arka plan videoları indirebilmemiz için hikayenin atmosferine uygun (Örn: sad man, empty dark room, rainy window) 1-3 kelimelik en az 3, en fazla 5 adet İNGİLİZCE kelimeden oluşan bir liste (pexels_keywords) ver.\n"
    )

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": MultiLangScriptOutput,
            }
        )

        result = json.loads(response.text)
        print("5 dilli senaryo başarıyla oluşturuldu!")
        return result

    except Exception as e:
        print(f"Gemini API hatası (Multi-Lang): {e}")
        return None


def generate_triple_lang_seo_scripts_long(topic):
    """
    Gemini API kullanarak 3 dilde (TR, EN, DE) UZUN (Full) senaryo ve her dil için SEO metadata üretir.
    Hikayeyi asla kısaltmaz, sadece TTS için düzenler ve kaliteli çeviri yapar.
    """
    print(f"Gemini API'ye '{topic[:60]}...' konusu ile bağlanılıyor (SEO MULTI-LANG LONG)...")
    client = genai.Client(api_key=GEMINI_API_KEY)

    prompt = (
        f"You are a viral YouTube storyteller and SEO expert. Generate LONG form (16:9) content for 3 languages (TR, EN, DE) based on this story: '{topic}'\n\n"
        f"RULES FOR ALL LANGUAGES:\n"
        f"1. SCRIPT RULES (NEVER SHORTEN!):\n"
        f"   - Do NOT summarize. Keep every detail, dialogue, and emotion.\n"
        f"   - Only fix grammar and clean for TTS.\n\n"
        f"2. SEO TITLE RULES:\n"
        f"   - Max 14 words.\n"
        f"   - Must create curiosity and a sense of continuation.\n"
        f"   - Avoid robotic/generic phrases and DO NOT use 'Reddit Story' wording.\n"
        f"   - Prefer formats like: 'My [person] Did [bad thing]… Here’s What Happened Next' OR 'I Found Out [something]… And It Got Worse'\n\n"
        f"3. SEO DESCRIPTION RULES:\n"
        f"   - 3–5 sentences.\n"
        f"   - Clearly explain the situation with emotional tension.\n"
        f"   - Encourage viewers to watch till the end.\n"
        f"   - Add max 8 hashtags (storytelling + niche tags). No spam.\n\n"
        f"4. PEXELS KEYWORDS: Provide 3-5 atmospheric ENGLISH keywords for background scenes.\n"
    )

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": TripleLangSEOScriptOutput,
            }
        )

        result = json.loads(response.text)
        print("3 dilli UZUN SEO senaryoları başarıyla oluşturuldu!")
        return result

    except Exception as e:
        print(f"Gemini API hatası (Triple SEO Long): {e}")
        return None

def score_story(raw_story, mode="shorts"):
    """
    Reddit hikayesini Gemini ile puanlar.
    Geri döner: (is_approved, skor, neden)
    """
    client = genai.Client(api_key=GEMINI_API_KEY)
    
    prompt = (
        f"Sen bir YouTube içerik editörüsün. Aşağıdaki Reddit hikayesini değerlendir.\n"
        f"HİKAYE: {raw_story}\n\n"
        f"KRİTERLER:\n"
        f"1) Duygusal çekicilik (kızgınlık, şok, empati var mı?)\n"
        f"2) Net çatışma veya twist var mı?\n"
        f"3) Tık tıklatacak başlık çıkar mı?\n"
        f"4) Eğer mode '{mode}' ise: " + ("60 saniyelik video için yeterli mi?" if mode == "shorts" else "3+ dakikalık video için yeterli mi?") + "\n\n"
        f"Sadece şu JSON formatında cevap ver, başka hiçbir şey yazma: {{\"karar\": \"EVET\", \"skor\": 7, \"neden\": \"kısa açıklama\"}}"
    )

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": StoryScore,
            }
        )
        result = json.loads(response.text)
        # Karar EVET ve skor 7 veya üzeriyse True
        is_approved = (result.get("karar") == "EVET" and result.get("skor", 0) >= 7)
        return is_approved, result.get("skor", 0), result.get("neden", "Açıklama yok.")
    except Exception as e:
        print(f"Puanlama hatası: {e}")
        return False, 0, str(e)

if __name__ == "__main__":

    res = generate_script_and_keywords("Uzaylıların dünyayı izlediğine dair bir teori")
    if res:
        print("\nSENARYO:\n", res.get("script"))
        print("\nARAMA KELİMESİ:\n", res.get("pexels_search_keyword"))
