from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import SchemeApplication, User
from app.security import get_current_user
from app.services.eligibility_service import EligibilityService

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatBody(BaseModel):
    user_id: int | None = None
    message: str
    language: str = "en"


def _calculate_age(dob_str: str | None) -> int | None:
    if not dob_str:
        return None
    try:
        dob = datetime.strptime(dob_str.strip(), "%Y-%m-%d")
        today = datetime.now()
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    except ValueError:
        return None


@router.post("")
@router.post("/", include_in_schema=False)
def chat(
    body: ChatBody,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mock multilingual civic assistant scoped to the authenticated user (demo only)."""
    if body.user_id is not None and body.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only chat using your own account.",
        )

    msg = (body.message or "").strip().lower()
    lang = (body.language or "en").lower()
    name = current_user.name or "Citizen"

    matches = EligibilityService.find_matching_schemes(
        annual_income=current_user.annual_income,
        state=current_user.state,
        caste_category=current_user.caste_category,
        gender=current_user.gender,
        age=_calculate_age(current_user.dob),
        db=db,
    )
    eligible_names = [m["name"] for m in matches if m.get("is_eligible")][:4]

    app_count = (
        db.query(SchemeApplication)
        .filter(SchemeApplication.user_id == current_user.id)
        .count()
    )

    if msg in ("hello", "hi", "namaste", "hey"):
        if lang == "te":
            reply = f"నమస్కారం {name}! నేను NagrIQ సహాయకుడిని (Demo/Mock Translation). పథకాల అర్హత లేదా దరఖాస్తు స్థితిని అడగండి."
        elif lang == "hi":
            reply = f"नमस्ते {name}! मैं NagrIQ सहायक हूँ (Demo/Mock Translation)। योजनाओं की पात्रता या आवेदन स्थिति पूछें।"
        else:
            note = f" (Demo/Mock Translation for '{lang}')" if lang != "en" else " (Demo Assistant)"
            reply = f"Namaste {name}! I am the NagrIQ assistant{note}. Ask me about eligible schemes or your application status."
    elif any(k in msg for k in ("status", "track", "application", "స్థితి", "स्थिति")):
        if lang == "te":
            reply = f"(Demo/Mock Translation) మీకు ప్రస్తుతం {app_count} దరఖాస్తు(లు) ఉన్నాయి. పూర్తి టైమ్‌లైన్ కోసం Tracker పేజీని చూడండి."
        elif lang == "hi":
            reply = f"(Demo/Mock Translation) आपके पास अभी {app_count} आवेदन हैं। पूरी टाइमलाइन के लिए Tracker पेज देखें।"
        else:
            note = f" (Demo/Mock Translation for '{lang}')" if lang != "en" else ""
            reply = f"You currently have {app_count} submitted application(s){note}. Open the Tracker page to view the full status timeline."
    elif any(k in msg for k in ("scheme", "eligible", "kisan", "pm", "farmer", "పథకం", "పథకాలు", "योजना")):
        scheme_list = ", ".join(eligible_names) if eligible_names else "PM Kisan Samman Nidhi, PMFBY, KCC"
        if lang == "te":
            reply = f"(Demo/Mock Translation) మీ ప్రొఫైల్ ప్రకారం అర్హత ఉన్న పథకాలు: {scheme_list}."
        elif lang == "hi":
            reply = f"(Demo/Mock Translation) आपकी प्रोफ़ाइल के अनुसार पात्र योजनाएँ: {scheme_list}।"
        else:
            note = f" (Demo/Mock Translation for '{lang}')" if lang != "en" else ""
            reply = f"Based on your profile{note}, top eligible schemes include: {scheme_list}. Open Schemes to check detailed reasons and apply."
    else:
        scheme_list = ", ".join(eligible_names[:3]) if eligible_names else "PM Kisan Samman Nidhi"
        if lang == "te":
            reply = f"(Demo/Mock Translation) మీకు {scheme_list} వంటి పథకాలు అందుబాటులో ఉన్నాయి. 'పథకాలు' లేదా 'స్థితి' అని అడగండి."
        elif lang == "hi":
            reply = f"(Demo/Mock Translation) आपके लिए {scheme_list} जैसी योजनाएँ उपलब्ध हैं। 'योजना' या 'स्थिति' पूछें।"
        else:
            note = f" (Demo/Mock Translation for '{lang}')" if lang != "en" else " (Demo Assistant)"
            reply = f"I can help check scheme eligibility or application status{note}. For your profile, top matches include: {scheme_list}."

    return {
        "response": reply,
        "language": lang,
        "is_demo_data": True,
        "source": "Mock Translation / Demo Assistant (no Bhashini API key)",
    }
