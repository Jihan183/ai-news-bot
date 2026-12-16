import os
import time
import feedparser
import requests
from google import genai

TELEGRAM_TOKEN = (os.environ.get("TELEGRAM_TOKEN") or "").strip()
CHAT_ID = (os.environ.get("CHAT_ID") or "").strip()

GEMINI_API_KEY = (os.environ.get("GEMINI_API_KEY") or "").strip()
GROQ_API_KEY = (os.environ.get("GROQ_API_KEY") or "").strip()
OPENROUTER_API_KEY = (os.environ.get("OPENROUTER_API_KEY") or "").strip()

gemini_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

RSS_FEEDS = [
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
    "https://venturebeat.com/category/ai/feed/"
]

sent_links = set()


def build_prompt(title, summary):
    return f"""
கீழே உள்ள தொழில்நுட்பச் செய்தியைப் படித்து, அதன் அசல் கருத்து சற்றும் மாறாமல் தமிழில் சுருக்கமாகத் தரவும்.

விதிமுறைகள்:
1. செய்திக்கு மிகப் பொருத்தமான, கவர்ச்சிகரமான ஒரு தலைப்பை (Heading) முதலில் கொடுக்கவும்.
2. அதற்கடுத்து செய்தியின் சாராம்சத்தை 5 முதல் 10 வரிகளுக்குள் தெளிவான, எளிய தமிழில் சுருக்கமாக எழுதவும்.
3. AI Agents, Automation போன்ற தொழில்நுட்பச் சொற்களைத் தேவைக்கேற்ப ஆங்கிலத்திலேயே பயன்படுத்தலாம்.
4. வேறு கூடுதல் முன்னுரை அல்லது விளக்கங்களைத் சேர்க்க வேண்டாம்.

தலைப்பு: {title}
விவரம்: {summary}
""".strip()


def call_gemini(prompt):
    if not GEMINI_API_KEY or not gemini_client:
        raise RuntimeError("GEMINI_API_KEY அமைக்கப்படவில்லை.")
    response = gemini_client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )
    text = (response.text or "").strip()
    if not text:
        raise RuntimeError("Gemini காலியான பதிலை (empty response) தந்தது.")
    return text


def call_groq(prompt):
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY அமைக்கப்படவில்லை.")
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "openai/gpt-oss-120b",
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.4
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    text = (data["choices"][0]["message"]["content"] or "").strip()
    if not text:
        raise RuntimeError("Groq காலியான பதிலை தந்தது.")
    return text


def call_openrouter(prompt):
    if not OPENROUTER_API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY அமைக்கப்படவில்லை.")
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "openrouter/free",
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.4
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=45)
    resp.raise_for_status()
    data = resp.json()
    text = (data["choices"][0]["message"]["content"] or "").strip()
    if not text:
        raise RuntimeError("OpenRouter காலியான பதிலை தந்தது.")
    return text


def summarize_and_translate(title, summary):
    prompt = build_prompt(title, summary)
    providers = [
        ("Gemini (Primary)", call_gemini),
        ("Groq (Fallback 1)", call_groq),
        ("OpenRouter (Fallback 2)", call_openrouter),
    ]

    last_error = None
    for name, fn in providers:
        try:
            print(f"[{name}] மூலம் செய்தி சுருக்கப்படுகிறது...")
            result = fn(prompt)
            print(f"[{name}] வெற்றிகரமாகப் பதிலளித்தது.")
            return result
        except Exception as e:
            last_error = e
            print(f"[{name}] தோல்வியடைந்தது: {e} -> அடுத்த LLM-க்கு மாறுகிறது...")

    raise RuntimeError(f"அனைத்து LLMs-உம் தோல்வியடைந்தன. கடைசிப் பிழை: {last_error}")


def send_telegram_message(text, link):
    if not TELEGRAM_TOKEN or not CHAT_ID:
        raise RuntimeError("TELEGRAM_TOKEN அல்லது CHAT_ID அமைக்கப்படவில்லை.")
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    suffix = f"\n\n🔗 முழு விவரம்: {link}"
    max_body_len = max(200, 3900 - len(suffix))
    clean_text = text[:max_body_len]
    message = f"{clean_text}{suffix}"
    payload = {
        "chat_id": CHAT_ID,
        "text": message
    }
    r = requests.post(url, json=payload, timeout=20)
    if not r.ok:
        raise RuntimeError(f"Telegram HTTP {r.status_code}: {r.text}")


def check_news():
    for feed_url in RSS_FEEDS:
        feed = feedparser.parse(feed_url)
        for entry in feed.entries[:2]:
            link = entry.get("link")
            if not link or link in sent_links:
                continue
            try:
                tamil_news = summarize_and_translate(entry.get("title", ""), entry.get("summary", ""))
                send_telegram_message(tamil_news, link)
                sent_links.add(link)
                print(f"Telegram-க்கு அனுப்பப்பட்டது: {link}")
                time.sleep(5)
            except Exception as e:
                print(f"செய்தி அனுப்புவதில் பிழை ({link}): {e}")


if __name__ == "__main__":
    print("AI News Bot (3-LLM Fallback) இயங்கத் தொடங்கிவிட்டது...")
    while True:
        check_news()
        time.sleep(900)