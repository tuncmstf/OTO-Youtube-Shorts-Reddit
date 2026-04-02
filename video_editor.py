import os
import codecs
import sys
import numpy as np

# PIL.Image.ANTIALIAS monkey-patch for older moviepy dependency versions
from PIL import Image, ImageDraw, ImageFont
if not hasattr(Image, 'ANTIALIAS'):
    Image.ANTIALIAS = Image.LANCZOS

from config import VIDEO_WIDTH, VIDEO_HEIGHT, OUTPUT_DIR, TEMP_DIR

# --- Windows'ta MoviePy'ın ImageMagick'i bulabilmesi için ---
os.environ["IMAGEMAGICK_BINARY"] = os.environ.get("IMAGEMAGICK_BINARY", r"C:\Program Files\ImageMagick-7.1.2-Q16-HDRI\magick.exe")
# -----------------------------------------------------------

from moviepy.editor import VideoFileClip, AudioFileClip, concatenate_videoclips, CompositeVideoClip, ImageClip
import moviepy.video.fx as vfx

# ─── Karaoke Altyazı Ayarları ────────────────────────────────────────────────
KARAOKE_WORDS_PER_LINE  = 1       # Aynı anda gösterilecek kelime sayısı
KARAOKE_FONT_SIZE       = 62      # Tüm kelimelerin font boyutu (px)
KARAOKE_FONT_PATH       = r"C:\Windows\Fonts\arialbd.ttf"
KARAOKE_TEXT_COLOR      = (255, 255, 255, 255)  # Beyaz — hepsi aynı
KARAOKE_STROKE_COLOR    = (0, 0, 0, 255)        # Siyah outline
KARAOKE_STROKE_WIDTH    = 3
KARAOKE_IMG_HEIGHT      = 140    # Frame yüksekliği (px)
KARAOKE_WORD_GAP        = 14     # Kelimeler arası yatay boşluk (px)
KARAOKE_MAX_WIDTH       = VIDEO_WIDTH - 80   # 1000px — yanlardan 40px pay
# ─────────────────────────────────────────────────────────────────────────────


def time_to_sec(t_str):
    """ VTT (00:00:01.200) veya SRT (00:00:01,200) zaman damgasını saniyeye çevirir. """
    try:
        t_str = t_str.strip().replace(',', '.')
        h, m, s = t_str.split(':')
        sec, ms = s.split('.')
        return int(h)*3600 + int(m)*60 + int(sec) + int(ms)/1000.0
    except Exception as e:
        print(f"[WARN] Zaman parse hatası: '{t_str}' -> {e}")
        return 0


def parse_vtt(vtt_file):
    """
    VTT / SRT dosyasından altyazı ifadelerini çıkarır.
    Her giriş birden fazla kelime içerebilir (Edge-TTS böyle üretir).
    """
    subs = []
    with codecs.open(vtt_file, 'r', 'utf-8') as f:
        lines = f.readlines()

    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if "-->" in line:
            times = line.split("-->")
            start = time_to_sec(times[0].strip())
            end   = time_to_sec(times[1].strip())
            i += 1
            text_lines = []
            while i < len(lines) and lines[i].strip() != "":
                stripped = lines[i].strip()
                if not stripped.isdigit():
                    text_lines.append(stripped)
                i += 1
            text = " ".join(text_lines).strip()
            if text and start < end:
                subs.append({"start": start, "end": end, "text": text})
        i += 1

    print(f"[INFO] VTT/SRT parse: {len(subs)} ifade bulundu.")
    return subs


def parse_vtt_words(vtt_file):
    """
    VTT ifadelerini TEK TEK kelimelere böler.
    Her ifadenin süresi, içindeki kelime sayısına orantılı olarak dağıtılır.
    """
    phrases    = parse_vtt(vtt_file)
    word_list  = []
    
    import string

    for phrase in phrases:
        words    = phrase['text'].split()
        if not words:
            continue
        duration = phrase['end'] - phrase['start']
        
        # Karakter bazlı ağırlıklandırma ve Hece Tahmini (Proportional Timing)
        weights = []
        for word in words:
            weight = len(word)
            # Cümle bitişlerindeki noktalama işaretleri motorun durup nefes aldığı anlardır
            if word.endswith('.') or word.endswith('!') or word.endswith('?'):
                weight += 6  # O kelimeye ekstra 'Bekleme/Es Süresi' ağırlığı veriyoruz
            weights.append(weight)
            
        total_weight = sum(weights)
        current_start = phrase['start']

        for k, word in enumerate(words):
            # Bu kelimenin süre payı (Ağırlık Puanı / Toplam Puan * Toplam Süre)
            if total_weight > 0:
                word_dur = (weights[k] / total_weight) * duration
            else:
                word_dur = duration / len(words)
                
            # Göz yormaması için ekrana basmadan önce noktalamaları tamamen temizle
            clean_word = word.translate(str.maketrans('', '', string.punctuation))
            if not clean_word.strip():
                clean_word = word
                
            word_list.append({
                'start': current_start,
                'end':   current_start + word_dur,
                'text':  clean_word
            })
            current_start += word_dur

    print(f"[INFO] Kelime bazlı parse: {len(word_list)} kelime zamanlandı.")
    return word_list


def render_karaoke_frame(words, highlight_idx, video_width, font_size=KARAOKE_FONT_SIZE, max_width=KARAOKE_MAX_WIDTH):
    """
    PIL ile kelime grubu çizer — tüm kelimeler aynı renk ve boyut.
    - Tüm kelimeler : beyaz, aynı font boyutu
    - Arka plan     : yok (şeffaf RGBA)
    - Genişlik taşarsa : font boyutu otomatik küçülür
    highlight_idx parametresi artık kullanılmıyor (ilerisi için korundu).
    """
    GAP = KARAOKE_WORD_GAP

    def load_font(size):
        return ImageFont.truetype(KARAOKE_FONT_PATH, size)

    font = load_font(font_size)

    # ── Toplam genişliği ölç ─────────────────────────────────────────────────
    def measure_total(f):
        probe_img  = Image.new('RGBA', (1, 1), (0, 0, 0, 0))
        probe_draw = ImageDraw.Draw(probe_img)
        total = 0
        for i, w in enumerate(words):
            bbox  = probe_draw.textbbox((0, 0), w, font=f)
            total += (bbox[2] - bbox[0])
            if i < len(words) - 1:
                total += GAP
        return total

    total_width = measure_total(font)

    # ── Taşarsa font boyutunu orantılı küçült ────────────────────────────────
    if total_width > max_width:
        scale    = max_width / total_width
        new_size = max(32, int(font_size * scale))
        font     = load_font(new_size)
        total_width = measure_total(font)

    # ── Gerçek frame'i oluştur ───────────────────────────────────────────────
    img_width  = video_width
    img_height = KARAOKE_IMG_HEIGHT

    img  = Image.new('RGBA', (img_width, img_height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Yatayda ortala
    x        = max(0, (img_width - total_width) // 2)
    center_y = img_height // 2

    for word in words:
        bbox = draw.textbbox((0, 0), word, font=font)
        ww   = bbox[2] - bbox[0]
        wh   = bbox[3] - bbox[1]
        y    = center_y - wh // 2

        # Siyah stroke (outline)
        sw = KARAOKE_STROKE_WIDTH
        for dx in range(-sw, sw + 1):
            for dy in range(-sw, sw + 1):
                if dx != 0 or dy != 0:
                    draw.text((x + dx, y + dy), word, font=font, fill=KARAOKE_STROKE_COLOR)

        # Asıl metin
        draw.text((x, y), word, font=font, fill=KARAOKE_TEXT_COLOR)
        x += ww + GAP

    return img


def create_karaoke_clips(word_subs, video_width, video_height, y_position, font_size=KARAOKE_FONT_SIZE, max_width=KARAOKE_MAX_WIDTH):
    """
    Kelime bazlı VTT listesini KARAOKE_WORDS_PER_LINE'lık gruplara böler.
    Her kelime anında: o kelime sarı/büyük, gruptaki diğerleri beyaz/küçük.
    PIL ImageClip kullanır — ImageMagick gerekmez.
    """
    clips  = []
    n      = len(word_subs)
    i      = 0

    while i < n:
        group = word_subs[i : i + KARAOKE_WORDS_PER_LINE]

        for j in range(len(group)):
            current = group[j]
            words   = [w['text'] for w in group]

            frame       = render_karaoke_frame(words, j, video_width, font_size, max_width)
            frame_array = np.array(frame)   # (H, W, 4) RGBA uint8

            clip = (
                ImageClip(frame_array, ismask=False)
                .set_start(current['start'])
                .set_end(current['end'])
                .set_position(('center', y_position))
            )
            clips.append(clip)

        i += KARAOKE_WORDS_PER_LINE

    return clips


def create_reddit_card(title_text, username="r/TrueOffMyChest", width=840):
    """
    PIL kullanarak Reddit tarzı şık bir gönderi kutusu çizer. 
    Kanal adı, avatar ve etkileşim ikonlarıyla birlikte aslına uygun bir UI oluşturur.
    """
    from PIL import Image, ImageDraw, ImageFont

    def load_font(size):
        try:
            return ImageFont.truetype(KARAOKE_FONT_PATH, size)
        except:
            return ImageFont.load_default()

    font_bold = load_font(42)
    font_regular = load_font(32)
    font_small = load_font(24)

    # Wrap title
    words = title_text.split()
    lines = []
    dummy_img = Image.new('RGB', (1, 1))
    dummy_draw = ImageDraw.Draw(dummy_img)

    current_line = []
    for word in words:
        current_line.append(word)
        bbox = dummy_draw.textbbox((0, 0), " ".join(current_line), font=font_bold)
        w = bbox[2] - bbox[0]
        if w > (width - 120):
            current_line.pop()
            lines.append(" ".join(current_line))
            current_line = [word]
    if current_line:
        lines.append(" ".join(current_line))

    # Yükseklik hesaplamaları
    header_h = 100
    footer_h = 80
    line_spacing = 15

    text_h = 0
    for line in lines:
        bbox = dummy_draw.textbbox((0, 0), line, font=font_bold)
        text_h += (bbox[3] - bbox[1]) + line_spacing

    box_height = header_h + text_h + footer_h

    # Şeffaf ana kutuyu oluştur (RGBA)
    img = Image.new('RGBA', (width + 40, box_height + 40), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Gölgelendirme (Drop Shadow)
    shadow_offset = 12
    draw.rounded_rectangle(
        [(20 + shadow_offset, 20 + shadow_offset), (width + 20 + shadow_offset, box_height + 20 + shadow_offset)],
        radius=25, fill=(0, 0, 0, 90)
    )

    # Beyaz Gövde
    draw.rounded_rectangle([(20, 20), (width + 20, box_height + 20)], radius=25, fill=(255, 255, 255, 255))

    # Avatar (Reddit Turuncusu)
    avatar_r = 24
    avatar_x, avatar_y = 60, 45
    draw.ellipse([(avatar_x, avatar_y), (avatar_x + avatar_r * 2, avatar_y + avatar_r * 2)], fill="#FF4500")

    # Kanal Adı (Username)
    draw.text((avatar_x + avatar_r * 2 + 15, avatar_y + 8), username, font=font_regular, fill=(100, 100, 100, 255))

    # Hikaye Metni (Title Text)
    current_y = header_h + 10
    for line in lines:
        draw.text((60, current_y), line, font=font_bold, fill=(20, 20, 20, 255))
        bbox = dummy_draw.textbbox((0, 0), line, font=font_bold)
        current_y += (bbox[3] - bbox[1]) + line_spacing

    # Footer (Sahte İkonlar)
    footer_y = box_height + 20 - 50
    draw.text((60, footer_y), "⬆ 9.9k", font=font_small, fill=(130, 130, 130, 255))
    draw.text((220, footer_y), "💬 1.2k", font=font_small, fill=(130, 130, 130, 255))
    draw.text((width - 150, footer_y), "➦ Share", font=font_small, fill=(130, 130, 130, 255))

    return img

def create_master_background(video_paths, max_duration_sec, target_format="short", master_filename="master_bg_temp.mp4"):
    """
    Pexels videolarini uygun olcekte birlestirir ve SESSIZ, YAZISIZ bir MP4 şablonu (template) olarak kaydeder.
    Bu, Smart Render yapisinin en onemli donanim koruyucusudur.
    """
    abs_temp_dir = os.path.abspath(TEMP_DIR)
    if not os.path.exists(abs_temp_dir):
        os.makedirs(abs_temp_dir)
        
    master_path = os.path.join(abs_temp_dir, master_filename)
    
    print(f"\n[INFO] 'Master Background Template' oluşturuluyor. Hedef Süre: {max_duration_sec:.1f} sn.")
    
    if target_format == "long":
        CANVAS_WIDTH, CANVAS_HEIGHT = 1920, 1080
    else:
        CANVAS_WIDTH, CANVAS_HEIGHT = 1080, 1920

    clips = []
    current_duration = 0

    for file in video_paths:
        try:
            clip = VideoFileClip(file)
            target_ratio = VIDEO_WIDTH / VIDEO_HEIGHT
            clip_ratio = clip.w / clip.h

            if clip_ratio > target_ratio:
                clip = clip.resize(height=VIDEO_HEIGHT)
                x_center = clip.w / 2
                clip = clip.crop(
                    x1=x_center - VIDEO_WIDTH / 2, y1=0,
                    x2=x_center + VIDEO_WIDTH / 2, y2=VIDEO_HEIGHT
                )
            else:
                clip = clip.resize(width=VIDEO_WIDTH)
                y_center = clip.h / 2
                clip = clip.crop(
                    x1=0, y1=y_center - VIDEO_HEIGHT / 2,
                    x2=VIDEO_WIDTH, y2=y_center + VIDEO_HEIGHT / 2
                )

            clips.append(clip)
            current_duration += clip.duration
            if current_duration >= max_duration_sec:
                break
        except Exception as e:
            print(f"Video {file} yüklenirken hata: {e}")

    if not clips:
        print("HATA: Hiç geçerli pexels klibi bulunamadı.")
        return None

    final_bg = concatenate_videoclips(clips, method="compose")
    final_bg = final_bg.subclip(0, min(final_bg.duration, max_duration_sec))
    
    # Eger "long" isteniyorsa, dikey videoyu bulanik arkaplan uzerine yerlestir
    if target_format == "long":
        from PIL import Image, ImageFilter
        def blur_frame(image_array):
            im = Image.fromarray(image_array)
            im = im.filter(ImageFilter.GaussianBlur(radius=30))
            return np.array(im)

        blurred_bg = final_bg.resize(width=CANVAS_WIDTH)
        y_center = blurred_bg.h / 2
        blurred_bg = blurred_bg.crop(
            x1=0, y1=y_center - CANVAS_HEIGHT / 2,
            x2=CANVAS_WIDTH, y2=y_center + CANVAS_HEIGHT / 2
        )
        blurred_bg = blurred_bg.fl_image(blur_frame)
        final_bg = CompositeVideoClip([blurred_bg, final_bg.set_position("center")])

    print("\nMASTER TEMPLATE RENDER EDILIYOR (Sadece 1 Kez) ...")
    
    try:
        final_bg.write_videofile(
            master_path,
            fps=30,
            codec="libx264",
            audio=False, # Sessiz
            preset="ultrafast",
            threads=4,
            logger=None
        )
        
        if os.path.exists(master_path):
            print(f"\nSUCCESS: Master sablon uretildi: {master_path}")
            return master_path
        return None
    except Exception as e:
        print(f"Master Render sırasında hata: {e}")
        return None

def add_language_overlay(master_bg_path, audio_path, vtt_path, filename="final.mp4", target_format="short", title_text="", username="r/TrueOffMyChest"):
    """
    Hazır arka plan sablonuna, o dilin sesini ve VTT karaoke alintilarini 'Fast Render' ile ekler.
    """
    abs_output_dir = os.path.abspath(OUTPUT_DIR)
    if not os.path.exists(abs_output_dir):
        os.makedirs(abs_output_dir)

    output_path = os.path.join(abs_output_dir, filename)
    print(f"\n[{filename.upper()}] Dili için Hızlı Render Basliyor...")

    if target_format == "long":
        CANVAS_WIDTH, CANVAS_HEIGHT = 1920, 1080
        SUB_FONT_SIZE = int(KARAOKE_FONT_SIZE * 1.5)
        SUB_MAX_WIDTH = CANVAS_WIDTH - 150
        SUB_Y_POS = "center" 
    else:
        CANVAS_WIDTH, CANVAS_HEIGHT = 1080, 1920
        SUB_FONT_SIZE = KARAOKE_FONT_SIZE
        SUB_MAX_WIDTH = KARAOKE_MAX_WIDTH
        SUB_Y_POS = "center"

    audio_clip = AudioFileClip(audio_path)
    audio_dur = audio_clip.duration
    
    print("Master bg yükleniyor ve sese göre kırpılıyor...")
    master_bg = VideoFileClip(master_bg_path)
    
    # Eger master_bg bekledigimizden kisa kalmissa (pexels klipleri yetmemisse), eldeki max uzerinden ilerler
    duration_to_use = min(master_bg.duration, audio_dur)
    master_bg = master_bg.subclip(0, duration_to_use)
    master_bg = master_bg.set_audio(audio_clip)

    word_subs = parse_vtt_words(vtt_path)
    print("Altyazilar isleniyor...")
    sub_clips = create_karaoke_clips(word_subs, CANVAS_WIDTH, CANVAS_HEIGHT, SUB_Y_POS, SUB_FONT_SIZE, SUB_MAX_WIDTH)

    hook_duration = 4.0
    hook_clips = []
    if title_text:
        from PIL import Image, ImageFilter
        def apply_hook_blur(image_array):
            im = Image.fromarray(image_array)
            return np.array(im.filter(ImageFilter.GaussianBlur(radius=20)))
            
        # Ensure hook doesn't exceed video duration
        safe_hook_dur = min(hook_duration, duration_to_use)
        bg_hook_blurred = master_bg.subclip(0, safe_hook_dur).fl_image(apply_hook_blur)
        bg_hook_blurred = bg_hook_blurred.set_start(0).set_position("center")
        
        reddit_img = create_reddit_card(title_text, username=username) 
        reddit_clip = (ImageClip(np.array(reddit_img), ismask=False)
                       .set_start(0)
                       .set_end(safe_hook_dur)
                       .set_position("center"))
        hook_clips = [bg_hook_blurred, reddit_clip]

    if sub_clips or hook_clips:
        final_video = CompositeVideoClip([master_bg] + sub_clips + hook_clips)
    else:
        final_video = master_bg

    try:
        final_video.write_videofile(
            output_path,
            fps=30,
            codec="libx264",
            audio_codec="aac",
            preset="ultrafast",
            threads=4,
            logger=None
        )
        if os.path.exists(output_path):
            print(f"✅ Bitti: {output_path}")
            return output_path
    except Exception as e:
        print(f"Hata: {e}")
        return None

def create_final_video(audio_path, vtt_path, video_paths, filename="final_video.mp4", target_format="short", title_text="", username="r/TrueOffMyChest"):
    """
    Eski akışlar (run_automation, run_dual_automation) için uyumluluk katmanı (Wrapper).
    """
    try:
        clip = AudioFileClip(audio_path)
        dur = clip.duration
        clip.close()
    except:
        dur = 60 # fallback
        
    master = create_master_background(video_paths, dur, target_format, master_filename=f"temp_master_{filename}")
    if master:
        return add_language_overlay(master, audio_path, vtt_path, filename, target_format, title_text, username)
    return None


