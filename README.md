# 🎬 OTO-Youtube-Shorts-Reddit

<div align="center">

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/Google%20Gemini-AI-4285F4?style=for-the-badge&logo=google&logoColor=white)
![YouTube](https://img.shields.io/badge/YouTube%20API-v3-FF0000?style=for-the-badge&logo=youtube&logoColor=white)
![MoviePy](https://img.shields.io/badge/MoviePy-Video%20Editing-00C853?style=for-the-badge)
![Edge TTS](https://img.shields.io/badge/Edge%20TTS-Speech-0078D4?style=for-the-badge&logo=microsoft&logoColor=white)

**Fully automated Reddit → YouTube Shorts pipeline**
*Scrape viral stories, generate AI scripts, render videos & auto-upload — all in one command.*

[Features](#-features) • [Architecture](#-architecture) • [Setup](#-setup) • [Usage](#-usage) • [API Keys](#-required-api-keys) • [Project Structure](#-project-structure)

</div>

---

## 🚀 Features

### 🤖 AI-Powered Content Pipeline
- **Gemini 2.5 Flash** for intelligent script generation with structured JSON output
- **AI Story Scoring** — Automatically rates Reddit stories (1-10) for viral potential, rejects low-quality content
- **SEO Optimization** — AI generates click-worthy titles, descriptions & hashtags per language

### 🌍 Multi-Language Support
Simultaneous content generation in **6 languages**:
| Language | TTS Voice | Flag |
|----------|-----------|------|
| Turkish | `tr-TR-EmelNeural` | 🇹🇷 |
| English | `en-US-AriaNeural` | 🇺🇸 |
| German | `de-DE-KatjaNeural` | 🇩🇪 |
| French | `fr-FR-DeniseNeural` | 🇫🇷 |
| Spanish | `es-ES-ElviraNeural` | 🇪🇸 |
| Portuguese | `pt-BR-FranciscaNeural` | 🇧🇷 |

### 🎥 Smart Video Rendering
- **Master Template Architecture** — Renders background video once, overlays per-language audio/subtitles (saves 80%+ CPU time)
- **Karaoke-Style Subtitles** — Word-by-word synchronized subtitles with PIL rendering (no ImageMagick dependency for text)
- **Reddit Card Hook** — Professional Reddit-style post card overlay for the first 4 seconds
- **Dual Format** — Supports both 9:16 (Shorts) and 16:9 (Long-form with blurred pillarbox)

### 📡 Automated Workflow
- **Reddit Scraping** — Pulls top stories from `r/AmItheAsshole` and `r/TrueOffMyChest` with character-length filtering
- **Pexels Integration** — Downloads atmospheric HD/UHD portrait background videos with multi-keyword scene matching
- **YouTube Auto-Upload** — OAuth2 authenticated upload with full metadata (title, description, tags, language, privacy)
- **Excel Reports** — Auto-generated `.xlsx` reports with render ID, SEO data per video

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        MAIN ORCHESTRATOR                        │
│                          (main.py)                              │
├──────────┬──────────┬──────────┬──────────┬──────────┬──────────┤
│          │          │          │          │          │          │
│  Reddit  │    AI    │   TTS    │  Pexels  │  Video   │ YouTube │
│ Scraper  │  Writer  │  Engine  │ Scraper  │  Editor  │Uploader │
│          │          │          │          │          │          │
│ reddit_  │ ai_      │ voice_   │ video_   │ video_   │youtube_ │
│ scraper  │ writer   │generator │ scraper  │ editor   │uploader │
│ .py      │ .py      │ .py      │ .py      │ .py      │ .py     │
└──────────┴──────────┴──────────┴──────────┴──────────┴──────────┘
     │           │          │          │          │          │
     ▼           ▼          ▼          ▼          ▼          ▼
  Reddit      Gemini     Edge-TTS   Pexels    MoviePy    YouTube
  JSON API    2.5 Flash   Azure     REST API   + PIL     Data API
                                                          v3
```

### Pipeline Flow

```
1. 📰 Scrape Reddit     →  Top stories from AITA / TrueOffMyChest
2. 🧠 AI Score Story    →  Gemini rates viral potential (7+/10 = approved)
3. ✍️ AI Generate Script →  Multi-lang scripts + SEO metadata (JSON)
4. 🎙️ TTS Generation    →  Edge-TTS → .mp3 audio + .vtt word-level subtitles
5. 🎬 Download Videos   →  Pexels atmospheric backgrounds (portrait HD)
6. 🖼️ Master Render     →  Single background template (1x heavy render)
7. 🔤 Language Overlay  →  Per-language: audio + karaoke subs (fast render)
8. 🚀 YouTube Upload    →  Auto-upload with SEO title/description/tags
9. 📊 Excel Report      →  Render ID, filename, SEO data saved to .xlsx
```

---

## 🛠️ Setup

### Prerequisites
- Python 3.9+
- [ImageMagick](https://imagemagick.org/script/download.php) (for MoviePy text rendering)
- FFmpeg (typically bundled with MoviePy)

### Installation

```bash
# 1. Clone the repo
git clone https://github.com/tuncmstf/OTO-Youtube-Shorts-Reddit.git
cd OTO-Youtube-Shorts-Reddit

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment variables
cp .env.example .env
# Edit .env with your actual API keys

# 4. Set up YouTube OAuth
cp client_secrets.example.json client_secrets.json
# Replace with your Google Cloud OAuth 2.0 credentials
# (First run will open browser for YouTube authorization)
```

---

## 🎮 Usage

```bash
python main.py
```

### Menu Options

| # | Mode | Description |
|---|------|-------------|
| 1 | Reddit Shorts | Random Reddit story → 60s vertical video |
| 2 | Reddit Standard | Random Reddit story → 3min video |
| 3 | Reddit Original | Full story, no trimming, TTS-cleaned |
| 4 | Manual Shorts | Custom topic → 60s vertical video |
| 5 | Manual Standard | Custom topic → 3min video |
| 6 | Manual Full | Custom topic → full-length |
| 7 | Dual Mode | SHORT + FULL video from same story |
| 8 | Multi-Lang | 6 languages, Smart Render |
| 9 | **SEO Triple-Lang** | **TR/EN/DE + SEO + Excel + Auto-Upload** |
| 10 | **SEO Long 16:9** | **TR/EN/DE long-form + SEO + Auto-Upload** |

### Recommended Production Mode
**Option 9** is the fully automated production pipeline:
```
Reddit → AI Score → AI Script (3 langs) → TTS → Pexels → Render → YouTube Upload → Excel Report
```

---

## 🔑 Required API Keys

| Key | Source | Free Tier |
|-----|--------|-----------|
| `GEMINI_API_KEY` | [Google AI Studio](https://aistudio.google.com/) | ✅ Yes |
| `GROQ_API_KEY` | [Groq Console](https://console.groq.com/) | ✅ Yes |
| `PEXELS_API_KEY` | [Pexels API](https://www.pexels.com/api/) | ✅ Yes (200 req/hr) |
| YouTube OAuth | [Google Cloud Console](https://console.cloud.google.com/) | ✅ Yes |

### YouTube OAuth Setup
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project → Enable **YouTube Data API v3**
3. Create **OAuth 2.0 Client ID** (Desktop Application)
4. Download the JSON → Save as `client_secrets.json`
5. First run will open browser for authorization → `token.pickle` will be created

---

## 📁 Project Structure

```
OTO-Youtube-Shorts-Reddit/
│
├── main.py                      # 🎛️  Main orchestrator & interactive menu
├── ai_writer.py                 # 🤖  Gemini AI script & SEO generation
├── reddit_scraper.py            # 📰  Reddit story scraper (JSON API)
├── voice_generator.py           # 🎙️  Edge-TTS voice & VTT subtitle engine
├── video_scraper.py             # 🎬  Pexels background video downloader
├── video_editor.py              # 🖼️  MoviePy renderer (master + overlay)
├── youtube_uploader.py          # 🚀  YouTube Data API v3 uploader
│
├── config.example.py            # ⚙️  Config template (copy to config.py)
├── .env.example                 # 🔐  Environment variables template
├── client_secrets.example.json  # 🔑  YouTube OAuth template
├── requirements.txt             # 📦  Python dependencies
├── .gitignore                   # 🚫  Git ignore rules
└── README.md                    # 📖  This file
```

### Generated at Runtime (not tracked by Git)
```
├── config.py                    # Your actual config (from .env)
├── .env                         # Your actual API keys
├── client_secrets.json          # Your YouTube OAuth credentials
├── token.pickle                 # YouTube auth token (auto-generated)
├── output/                      # Rendered final videos (.mp4)
├── temp/                        # Temporary audio, VTT, background clips
└── reports/                     # Excel SEO reports (.xlsx)
```

---

## 📊 Output Examples

Each production run generates:
- **Video file** → `output/SEO_Shorts_EN_1774969247.mp4`
- **Excel report** → `reports/seo_results_1774969247.xlsx`

Excel report columns:
| Render ID | Language | Filename | SEO Title | SEO Description |
|-----------|----------|----------|-----------|-----------------|
| 1774969247 | EN | SEO_Shorts_EN_... | My Sister Stole My... | A heartbreaking story... #shorts |

---

## ⚠️ Disclaimer

This project is for **educational and personal use**. Please respect:
- Reddit's [Terms of Service](https://www.redditinc.com/policies/user-agreement)
- YouTube's [Community Guidelines](https://www.youtube.com/howyoutubeworks/policies/community-guidelines/)
- Pexels [License](https://www.pexels.com/license/) (free for commercial use)

---

<div align="center">

Made with ❤️ and Python

</div>
