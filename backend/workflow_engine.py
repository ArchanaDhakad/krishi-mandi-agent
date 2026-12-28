import json
import time
from sqlalchemy.orm import Session
from backend.database import WorkflowRun

from backend.agents.voice_vision import process_voice_and_image
from backend.agents.mandi_agent import get_mandi_prices
from backend.agents.spoilage_agent import calculate_spoilage_and_profit
from backend.agents.pool_agent import find_transport_pool

def execute_with_retry(func, *args, retries=3, delay=2):
    for attempt in range(retries):
        try:
            return func(*args)
        except Exception as e:
            if attempt == retries - 1:
                raise e
            time.sleep(delay * (attempt + 1))

def run_agentic_workflow(db: Session, run_id: int, text_query: str = "", user_prefs: dict = None):
    run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
    if not run:
        return None

    try:
        if run.status == "INIT":
            extracted = execute_with_retry(
                process_voice_and_image, run.audio_path, run.image_path, text_query
            )
            run.extracted_data = json.dumps(extracted, ensure_ascii=False)
            run.status = "VISION_VOICE_DONE"
            db.commit()

        extracted = json.loads(run.extracted_data)

        if run.status == "VISION_VOICE_DONE":
            rates = execute_with_retry(
                get_mandi_prices, extracted.get("crop"), extracted.get("location")
            )
            run.mandi_rates = json.dumps(rates, ensure_ascii=False)
            run.status = "MANDI_FETCHED"
            db.commit()

        rates = json.loads(run.mandi_rates)

        if run.status == "MANDI_FETCHED":
            analysis = execute_with_retry(
                calculate_spoilage_and_profit, extracted, rates
            )
            run.spoilage_analysis = json.dumps(analysis, ensure_ascii=False)
            run.status = "SPOILAGE_DONE"
            db.commit()

        analysis = json.loads(run.spoilage_analysis)

        if run.status == "SPOILAGE_DONE":
            pool_info, reply_text, audio_out = execute_with_retry(
                find_transport_pool, db, run.id, run.farmer_name, extracted, analysis, user_prefs
            )
            run.pooling_result = json.dumps(pool_info, ensure_ascii=False)
            run.final_hindi_reply = reply_text
            run.reply_audio_path = audio_out
            run.status = "COMPLETED"
            db.commit()

        return run

    except Exception as e:
        run.error_log = str(e)
        db.commit()
        raise e