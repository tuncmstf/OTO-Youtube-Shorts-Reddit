import os
import pickle
import google.oauth2.credentials
import google_auth_oauthlib.flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from google_auth_oauthlib.flow import InstalledAppFlow

# YouTube Data API Ayarları
CLIENT_SECRETS_FILE = "client_secrets.json"
TOKEN_PICKLE_FILE = "token.pickle"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
API_SERVICE_NAME = "youtube"
API_VERSION = "v3"

def get_authenticated_service():
    """ Kimlik doğrulama işlemini yapar ve YouTube servisini döndürür. """
    credentials = None
    
    # Daha önce alınmış bir token varsa onu yükle
    if os.path.exists(TOKEN_PICKLE_FILE):
        with open(TOKEN_PICKLE_FILE, 'rb') as token:
            credentials = pickle.load(token)
            
    # Geçerli kimlik bilgisi yoksa veya süresi dolmuşsa yeni al
    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            from google.auth.transport.requests import Request
            credentials.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS_FILE, SCOPES)
            credentials = flow.run_local_server(port=0)
        
        # Gelecekte kullanmak üzere token'ı kaydet
        with open(TOKEN_PICKLE_FILE, 'wb') as token:
            pickle.dump(credentials, token)

    return build(API_SERVICE_NAME, API_VERSION, credentials=credentials)

def upload_video(file_path, title, description, tags=None, category_id="22", privacy_status="private", made_for_kids=False, language="en"):
    """
    Belirtilen videoyu YouTube'a yükler.
    
    Args:
        file_path (str): Video dosyasının tam yolu.
        title (str): Video başlığı.
        description (str): Video açıklaması.
        tags (list): Hashtag/Etiket listesi.
        category_id (str): Video kategorisi (22 = People & Blogs).
        privacy_status (str): "public", "private", "unlisted".
        made_for_kids (bool): Çocuklara özel mi?
        language (str): Ses ve metin dili (Örn: "en", "tr").
    """
    if not os.path.exists(file_path):
        print(f"❌ Hata: Video dosyası bulunamadı: {file_path}")
        return False

    print(f"🚀 YouTube'a yükleme başlatılıyor: {title}")
    youtube = get_authenticated_service()

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": category_id,
            "defaultAudioLanguage": language,
            "defaultLanguage": language
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": made_for_kids
        }
    }

    # Video dosyasını hazırla
    media = MediaFileUpload(file_path, chunksize=-1, resumable=True, mimetype="video/mp4")

    try:
        request = youtube.videos().insert(
            part="snippet,status",
            body=body,
            media_body=media
        )
        
        print("⏳ Video verisi gönderiliyor...")
        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                print(f"   % {int(status.progress() * 100)} yüklendi...")

        print(f"✅ Başarıyla yüklendi! Video ID: {response.get('id')}")
        return response.get('id')

    except HttpError as e:
        print(f"❌ YouTube API Hatası: {e}")
        return False
    except Exception as e:
        print(f"❌ Beklenmedik Hata: {e}")
        return False

if __name__ == "__main__":
    # Test amaçlı direkt çalıştırma dosyası
    print("YouTube Uploader Test Modu")
    # Dosya varsa test edilebilir (Örn: upload_video("test.mp4", "Test Başlık", "Test Açıklama"))
