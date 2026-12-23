import os
import time
import random
from urllib.parse import quote
import requests

# ====== إعدادات سهلة التعديل ======
TARGET_XP = 99999999999999        # السكربت هيقف أول ما يجمع الرقم ده
MIN_DELAY = 360         # أقل وقت انتظار بين التدريبات (بالثواني)
MAX_DELAY = 360        # أكبر وقت انتظار بين التدريبات (بالثواني)
USE_LEGENDARY = True   # خليه False لو لاحظت إنه بيخصم 100 جوهرة
# ===================================

JWT_TOKEN = os.environ["DUO_JWT_TOKEN"]
CSRF_TOKEN = os.environ["DUO_CSRF_TOKEN"]
USER_ID = os.environ["DUO_USER_ID"]

BASE_HEADERS = {
    "accept": "application/json; charset=UTF-8",
    "accept-language": "en-US,en;q=0.9,ar;q=0.8",
    "authorization": f"Bearer {JWT_TOKEN}",
    "content-type": "application/json; charset=UTF-8",
    "cookie": (
        f"lu=https://www.duolingo.com/; "
        f"initial_referrer=$direct; "
        f"lr=; lp=splash; logged_in=true; "
        f"csrf_token={CSRF_TOKEN}; "
        f"logged_out_uuid={USER_ID}; "
        f"lang=ar; jwt_token={JWT_TOKEN}"
    ),
    "origin": "https://www.duolingo.com",
    "referer": "https://www.duolingo.com/",
    "user-agent": "Mozilla/5.0 (Linux; Android 16; 24117RN76G) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/107.0.0.0 Mobile Safari/537.36",
    "x-amzn-trace-id": f"User={USER_ID}",
    "x-requested-with": "XMLHttpRequest"
}


def fetch_story_ids():
    url = "https://stories.duolingo.com/api2/stories?fromLanguage=ar&learningLanguage=en&illustrationFormat=svg"
    res = requests.get(url, headers=BASE_HEADERS, timeout=15)
    res.raise_for_status()
    ids = []

    def walk(obj):
        if isinstance(obj, dict):
            val = obj.get("id")
            if isinstance(val, str) and val.startswith("en-ar-"):
                ids.append(val)
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for item in obj:
                walk(item)

    walk(res.json())
    return list(dict.fromkeys(ids))


def fetch_skills():
    url = f"https://www.duolingo.com/2017-06-30/users/{USER_ID}?fields=currentCourse"
    res = requests.get(url, headers=BASE_HEADERS, timeout=15)
    res.raise_for_status()
    found = []

    def walk(obj):
        if isinstance(obj, dict):
            if "skillId" in obj and isinstance(obj["skillId"], str):
                found.append({"skillId": obj["skillId"], "levelIndex": obj.get("levelIndex", 0)})
            elif "skillIds" in obj and isinstance(obj["skillIds"], list) and obj["skillIds"]:
                if isinstance(obj["skillIds"][0], str):
                    found.append({"skillId": obj["skillIds"][0], "levelIndex": obj.get("levelIndex", 0)})
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for item in obj:
                walk(item)

    walk(res.json())
    unique, seen = [], set()
    for item in found:
        if item["skillId"] not in seen:
            seen.add(item["skillId"])
            unique.append(item)
    return unique


def run_legendary(skills):
    skill = random.choice(skills)
    payload = {
        "challengeTypes": ["translate", "listen", "select", "match", "assist", "judge"],
        "fromLanguage": "ar",
        "learningLanguage": "en",
        "isFinalLevel": False,
        "isV2": True,
        "juicy": True,
        "smartTipsVersion": 2,
        "type": "LEGENDARY_LEVEL",
        "skillId": skill["skillId"],
        "skillIds": [skill["skillId"]],
        "levelIndex": skill["levelIndex"],
        "levelSessionIndex": 0
    }

    start_res = requests.post("https://www.duolingo.com/2017-06-30/sessions", headers=BASE_HEADERS, json=payload, timeout=15)
    if start_res.status_code != 200:
        return start_res.status_code, 0, f"Legendary ({skill['skillId'][:8]})"

    session = start_res.json()
    now = int(time.time())
    session.update({
        "heartsLeft": 5,
        "startTime": now - random.randint(60, 140),
        "endTime": now,
        "failed": False,
        "maxInLessonStreak": random.randint(8, 12),
        "shouldLearnThings": True
    })

    end_res = requests.put(f"https://www.duolingo.com/2017-06-30/sessions/{session['id']}", headers=BASE_HEADERS, json=session, timeout=15)
    if end_res.status_code != 200:
        return end_res.status_code, 0, "Legendary (End)"

    return 200, end_res.json().get("xpGain", 0), f"Legendary ({skill['skillId'][:8]})"


def run_random_story(story_ids):
    raw_id = random.choice(story_ids)
    encoded_id = quote(raw_id)
    mode = random.choice(["READ", "LISTEN", "CONVERSATION"])

    url = f"https://stories.duolingo.com/api2/stories/{encoded_id}/complete"
    payload = {
        "awardXp": True,
        "completedBonusChallenge": True,
        "fromLanguage": "ar",
        "hasXpBoost": True,
        "illustrationFormat": "svg",
        "isFeaturedStoryInPracticeHub": True,
        "isLegendaryMode": False,
        "isV2Redo": False,
        "isV2Story": True,
        "learningLanguage": "en",
        "masterVersion": False,
        "maxScore": 6,
        "mode": mode,
        "numHintsUsed": 0,
        "score": 6,
        "startTime": int(time.time()) - random.randint(45, 120),
        "storyId": encoded_id
    }

    res = requests.post(url, headers=BASE_HEADERS, json=payload, timeout=15)
    if res.status_code != 200:
        return res.status_code, 0, f"Story ({raw_id})"

    return 200, res.json().get("awardedXp", 0), f"Story [{mode}]"


def run_global_practice():
    payload = {
        "challengeTypes": ["translate", "listen", "select", "match", "assist", "judge"],
        "fromLanguage": "ar",
        "isFinalLevel": False,
        "isV2": True,
        "juicy": True,
        "learningLanguage": "en",
        "smartTipsVersion": 2,
        "type": "GLOBAL_PRACTICE"
    }

    start_res = requests.post("https://www.duolingo.com/2017-06-30/sessions", headers=BASE_HEADERS, json=payload, timeout=15)
    if start_res.status_code != 200:
        return start_res.status_code, 0, "Global Practice (Start)"

    session = start_res.json()
    now = int(time.time())
    session.update({
        "heartsLeft": 5,
        "startTime": now - random.randint(45, 120),
        "endTime": now,
        "failed": False,
        "maxInLessonStreak": random.randint(7, 10),
        "shouldLearnThings": True
    })

    end_res = requests.put(f"https://www.duolingo.com/2017-06-30/sessions/{session['id']}", headers=BASE_HEADERS, json=session, timeout=15)
    if end_res.status_code != 200:
        return end_res.status_code, 0, "Global Practice (End)"

    return 200, end_res.json().get("xpGain", 0), "Global Practice"


def main():
    print("جاري تحميل القصص والمهارات...")
    story_ids = fetch_story_ids()
    skills = fetch_skills() if USE_LEGENDARY else []
    print(f"تم تحميل {len(story_ids)} قصة و {len(skills)} مهارة.\n")

    total_xp = 0
    step = 1

    while total_xp < TARGET_XP:
        try:
            roll = random.random()
            if USE_LEGENDARY and skills and roll < 0.45:
                status, xp, label = run_legendary(skills)
            elif story_ids and roll < 0.85:
                status, xp, label = run_random_story(story_ids)
            else:
                status, xp, label = run_global_practice()

            if status in (401, 403, 429):
                print(f"[{step}] توقف احترازي بسبب كود: {status} ({label})")
                break

            total_xp += xp
            print(f"[{step}] {label} | +{xp} XP | الإجمالي: {total_xp}/{TARGET_XP}")

        except requests.RequestException as e:
            print(f"[{step}] خطأ في الاتصال: {e}")

        if total_xp >= TARGET_XP:
            print("\nتم الوصول للهدف المطلوب، تم إيقاف السكربت.")
            break

        wait_sec = random.randint(MIN_DELAY, MAX_DELAY)
        print(f"انتظار {wait_sec} ثانية...\n")
        time.sleep(wait_sec)
        step += 1


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nتم الإيقاف يدوياً.")
