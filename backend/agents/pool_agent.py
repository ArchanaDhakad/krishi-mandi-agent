import os
import requests
from gtts import gTTS
from dotenv import load_dotenv
from sqlalchemy.orm import Session
from backend.database import TransportPool

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

LANGUAGE_NAMES = {
    "hi": "शुद्ध हिंदी (देवनागरी)",
    "en": "English",
    "ta": "Tamil (தமிழ்)",
    "gu": "Gujarati (ગુજરાતી)",
    "mr": "Marathi (मराठी)",
    "pa": "Punjabi (ਪੰਜਾਬੀ)",
    "bn": "Bengali (বাংলা)",
    "te": "Telugu (తెలుగు)"
}

def translate_text_if_needed(hindi_text: str, target_lang: str) -> str:
    if target_lang == "hi" or not GEMINI_API_KEY:
        return hindi_text

    lang_label = LANGUAGE_NAMES.get(target_lang, "English")
    host = "https://generativelanguage" + ".googleapis.com"
    url = f"{host}/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"

    prompt = f"Translate the following Indian agricultural mandi advisory accurately into {lang_label}. Keep numbers and currency clear. Return only the translated text:\n\n{hindi_text}"
    try:
        res = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=10)
        res.raise_for_status()
        return res.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        return hindi_text

def find_transport_pool(db: Session, run_id: int, farmer_name: str, extracted: dict, analysis: list, user_prefs: dict = None):
    user_prefs = user_prefs or {}
    target_lang = user_prefs.get("lang_mode", "hi")
    voice_slow = user_prefs.get("voice_speed", "normal") == "slow"

    best_mandi = analysis[0]
    location = extracted.get("location", "उज्जैन")
    crop = extracted.get("crop", "Tomato")
    qty_kg = float(extracted.get("quantity_kg", 500))

    if qty_kg >= 5000:
        bulk_discount = round(best_mandi["solo_transport_cost"] * 0.12, 2)
        final_profit = round(best_mandi["net_profit_solo"] + bulk_discount, 2)
        pool_info = {
            "pool_found": True,
            "is_bulk": True,
            "message": f"थोक मात्रा ({int(qty_kg):,} किग्रा) के लिए {best_mandi['vehicle_info']} पर 12% थोक ट्रांसपोर्ट छूट (₹{int(bulk_discount):,}) लागू की गई है। कुल शुद्ध मुनाफा: ₹{int(final_profit):,}"
        }
        hindi_base = (
            f"नमस्ते {farmer_name} जी! आपकी {int(qty_kg)} किलो {crop} की बड़ी खेप के लिए सबसे उत्तम {best_mandi['mandi']} है, "
            f"जहाँ भाव {best_mandi['price_per_kg']} रुपये प्रति किलो है। इसके लिए {best_mandi['vehicle_info']} लगेंगे। "
            f"किराया, {best_mandi['spoilage_pct']} प्रतिशत खराब होने का जोखिम और 12 प्रतिशत थोक किराया छूट जोड़ने के बाद "
            f"आपको लगभग {int(final_profit)} रुपये का शुद्ध मुनाफा होगा।"
        )
    else:
        existing_pool = db.query(TransportPool).filter(
            TransportPool.target_mandi == best_mandi["mandi"],
            TransportPool.status == "OPEN"
        ).first()

        if existing_pool and (existing_pool.quantity_kg + qty_kg) <= 2500:
            existing_pool.status = "MATCHED"
            db.commit()

            shared_transport = round(best_mandi["solo_transport_cost"] * 0.5, 2)
            saved_amount = round(best_mandi["solo_transport_cost"] - shared_transport, 2)
            pooled_net_profit = round(best_mandi["net_profit_solo"] + saved_amount, 2)

            pool_info = {
                "pool_found": True,
                "is_bulk": False,
                "message": f"वाहन साझाकरण सफल! {existing_pool.village_location} के {existing_pool.farmer_name} जी के साथ वाहन साझा करने पर ₹{int(saved_amount):,} की बचत होगी। कुल शुद्ध मुनाफा: ₹{int(pooled_net_profit):,}"
            }
            hindi_base = (
                f"नमस्ते {farmer_name} जी! आपकी {int(qty_kg)} किलो {crop} के लिए सबसे बढ़िया {best_mandi['mandi']} है, "
                f"जहाँ भाव {best_mandi['price_per_kg']} रुपये किलो है। अच्छी खबर यह है कि {existing_pool.village_location} के "
                f"{existing_pool.farmer_name} जी भी इसी मंडी जा रहे हैं। उनके साथ वाहन साझा करने पर आपके {int(saved_amount)} रुपये बचेंगे, "
                f"और आपका कुल शुद्ध मुनाफा {int(pooled_net_profit)} रुपये होगा।"
            )
        else:
            new_pool = TransportPool(
                farmer_name=farmer_name,
                village_location=location,
                target_mandi=best_mandi["mandi"],
                crop=crop,
                quantity_kg=qty_kg,
                status="OPEN"
            )
            db.add(new_pool)
            db.commit()

            pool_info = {
                "pool_found": False,
                "is_bulk": False,
                "message": "आपका अनुरोध वाहन साझाकरण सूची में जोड़ दिया गया है। पास के किसी किसान के जुड़ते ही आपको सूचित किया जाएगा।"
            }
            hindi_base = (
                f"नमस्ते {farmer_name} जी! आपकी {int(qty_kg)} किलो {crop} के लिए सबसे बढ़िया {best_mandi['mandi']} है, "
                f"जहाँ भाव {best_mandi['price_per_kg']} रुपये किलो है। किराया और {best_mandi['spoilage_pct']} प्रतिशत खराब होने का जोखिम काटने के बाद "
                f"आपको {int(best_mandi['net_profit_solo'])} रुपये का शुद्ध मुनाफा होगा।"
            )

    final_reply_text = translate_text_if_needed(hindi_base, target_lang)

    os.makedirs("uploads", exist_ok=True)
    audio_out_path = f"uploads/reply_{run_id}.mp3"
    try:
        tts = gTTS(text=final_reply_text, lang=target_lang, slow=voice_slow)
        tts.save(audio_out_path)
    except Exception:
        tts = gTTS(text=hindi_base, lang="hi", slow=voice_slow)
        tts.save(audio_out_path)

    return pool_info, final_reply_text, audio_out_path