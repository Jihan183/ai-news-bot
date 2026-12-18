# AIAgentsNEWS (`@AIAgentsEraNEWSBot`) — 24/7 இலவச தமிழ் AI செய்தி Bot

## BY: MOHAMAD JIHAN SAYIDHU. ( SJ / SimJ )

இந்தத் திட்டம் AI தொடர்பான சமீபத்திய செய்திகளைத் தானாகச் சேகரித்து, **3 இலவச AI மாதிரிகள் (Gemini → Groq → OpenRouter)** மூலம் **5 முதல் 10 வரிகளுக்குள் தமிழில் சுருக்கி**, **GitHub Actions** வழியாக **100% இலவசமாக (கிரெடிட்/டெபிட் கார்டு தேவையின்றி) 24/7** உங்கள் **Telegram** கணக்கிற்கு அனுப்பும் ஒரு தானியங்கி அமைப்பாகும்.

---

## இது என்னென்ன வேலைகளைச் செய்யும்?

1. **15-நிமிட புதிய செய்தி வடிகட்டி (15-Minute Freshness Filter):**
   மூலச் செய்தி (RSS Feed) வெளியாகி **அதிகபட்சம் 15 நிமிடங்களுக்குள்** உள்ள புதிய AI செய்திகளை மட்டுமே தேர்ந்தெடுக்கும் (`MAX_AGE_SECONDS = 15 * 60`).
2. **நகல் செய்தி தடுப்பு (`sent_links.txt`):**
   ஏற்கனவே அனுப்பப்பட்ட செய்தி இணைப்புகள் `sent_links.txt` கோப்பில் சேமிக்கப்பட்டு, ஒரே செய்தி மீண்டும் மீண்டும் அனுப்பப்படாமல் தடுக்கப்படும்.
3. **3-LLM Fallback தமிழ்ச் சுருக்கம் (5–10 வரிகள்):**
   * **முதல் முயற்சி (LLM 1):** Google Gemini (`gemini-2.5-flash`) மூலம் செய்தியை 5–10 வரிகளுக்குள் தமிழில் சுருக்கும்.
   * **இரண்டாவது முயற்சி (LLM 2 — Fallback):** Gemini கிடைக்காதபோதோ அல்லது இலவச வரம்பு முடிந்தபோதோ தானாகவே Groq (`llama-3.3-70b-versatile`) மாதிரியைப் பயன்படுத்தும்.
   * **மூன்றாவது முயற்சி (LLM 3 — Fallback):** முதல் இரண்டும் செயல்படாத நிலையில் OpenRouter (`openrouter/free`) வழியாகச் சுருக்கத்தை உருவாக்கும்.
4. **Telegram தானியங்கி அனுப்புதல்:**
   உருவாக்கப்பட்ட 5–10 வரி தமிழ் சுருக்கத்தையும் மூலச் செய்தி இணைப்பையும் உங்கள் Telegram `CHAT_ID`-க்கு நேரடியாக அனுப்பும்.

---

## இது 100% இலவசமா? 24/7 இயங்குமா?

* **100% இலவசம் (கார்டு தேவையில்லை):**
  GitHub Actions, GitHub Repository Secrets, மற்றும் பயன்படுத்தப்படும் இலவச LLM / RSS / Telegram Bot APIs ஆகியவை கிரெடிட் அல்லது டெபிட் கார்டு எதுவும் இல்லாமல் அமைக்கப்பட்டுள்ளன.
* **24/7 (24 மணி நேரம் × 7 நாட்கள்) தானியங்கி இயக்கம்:**
  உங்கள் லேப்டாப் அல்லது கணினி **Shutdown / Off** செய்யப்பட்டிருந்தாலும், `.github/workflows/news_bot.yml`-இல் உள்ள cron schedule (`*/5 * * * *`) மற்றும் GitHub-இன் cloud runner மூலம் இது **24/7** தானாக இயங்கும்.
  *(குறிப்பு: GitHub Actions cron schedule குறைந்தபட்சம் 5 நிமிட இடைவெளியில் இயங்கும்; GitHub சர்வர் நெரிசலைப் பொறுத்து சில நிமிடங்கள் தாமதம் ஏற்படலாம்).*

---

## இதை எப்படி உருவாக்கினேன் / அமைத்தேன்?

1. **Telegram Bot & Chat ID:** `@BotFather` மூலம் `AIAgentsNEWS` (`@AIAgentsEraNEWSBot`) உருவாக்கப்பட்டு `TELEGRAM_TOKEN` மற்றும் `CHAT_ID` பெறப்பட்டன.
2. **3 இலவச LLM API Keys:** Google AI Studio, Groq Console, மற்றும் OpenRouter ஆகியவற்றிலிருந்து புதிய API Keys உருவாக்கப்பட்டன.
3. **உள்ளூர் மேம்பாடு & Git Push:** VS Code, Python, மற்றும் Git Bash பயன்படுத்தி `bot.py`, `requirements.txt`, மற்றும் `.github/workflows/news_bot.yml` கோப்புகள் தயாரிக்கப்பட்டு `ai-news-bot` repository-க்கு push செய்யப்பட்டன.
4. **பாதுகாப்பான Secrets:** எந்த API Key அல்லது Token-உம் குறியீட்டிற்குள் நேரடியாக வைக்கப்படாமல், GitHub **Settings → Secrets and variables → Actions** பகுதியில் (`TELEGRAM_TOKEN`, `CHAT_ID`, `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`) பாதுகாப்பாகச் சேமிக்கப்பட்டுள்ளன.

---

## Repository கட்டமைப்பு (Structure)

```text
ai-news-bot/
├── .github/
│   └── workflows/
│       └── news_bot.yml      # 24/7 GitHub Actions workflow (cron */5 + manual trigger)
├── bot.py                    # செய்தி சேகரிப்பு, 15-நிமிட வடிகட்டி, 3-LLM fallback, Telegram அனுப்புதல்
├── requirements.txt          # தேவையான Python நூலகங்கள் (feedparser, requests, google-genai)
├── sent_links.txt            # ஏற்கனவே அனுப்பப்பட்ட செய்தி இணைப்புகளின் பட்டியல்
└── README.md                 # திட்ட வழிகாட்டி மற்றும் ஆவணம்


## BY: MOHAMAD JIHAN SAYIDHU. ( SJ / SimJ )

