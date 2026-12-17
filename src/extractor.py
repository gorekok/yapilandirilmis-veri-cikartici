import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

from src.schema import FeedbackAnalysis

load_dotenv()

SYSTEM_INSTRUCTION = """
Sen bir müşteri geri bildirimi analiz motorusun.
Görevin, verilen metni incelemek ve kurallara tam uyumlu yapılandırılmış veri üretmektir.

Kurallar:
- Yalnızca verilen metindeki bilgiye dayan; varsayım uydurma.
- Metin çok kısaysa, belirsizse veya anlamsız karakterler içeriyorsa:
  - category için uygun bir kategori seç (genelde "Diğer"),
  - sentiment için net bir duygu yoksa "Nötr" seç,
  - urgency için acil/kritik bir durum yoksa "Düşük" seç,
  - summary ve recommended_action alanlarını kısa, net ve en az 5 karakter olacak şekilde doldur.
- Türkçe ve profesyonel bir dil kullan.
"""


def get_client() -> genai.Client:
    """Ortam değişkenindeki API anahtarıyla Gemini istemcisi oluşturur."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY bulunamadı. Lütfen proje kök dizininde .env dosyası oluşturup "
            "GEMINI_API_KEY=anahtariniz şeklinde tanımlayın."
        )
    return genai.Client(api_key=api_key)


def _is_retryable_api_error(exc: Exception) -> bool:
    """Geçici sunucu yoğunluğu (503) veya hız sınırı (429) hatalarını tespit eder."""
    if isinstance(exc, errors.ServerError) and getattr(exc, "status_code", None) == 503:
        return True
    if isinstance(exc, errors.ClientError) and getattr(exc, "status_code", None) == 429:
        return True
    error_text = str(exc)
    return "503" in error_text or "UNAVAILABLE" in error_text or "429" in error_text


def analyze_feedback(
    text: str,
    client: genai.Client | None = None,
    model: str = "gemini-3.5-flash-lite",
    max_retries: int = 3,
) -> FeedbackAnalysis:
    """Tek bir geri bildirim metnini analiz edip FeedbackAnalysis nesnesi döndürür."""
    cleaned_text = (text or "").strip()
    if not cleaned_text:
        return FeedbackAnalysis(
            category="Diğer",
            sentiment="Nötr",
            urgency="Düşük",
            summary="Boş veya içeriksiz metin girdisi alındı.",
            recommended_action="Kullanıcıdan geçerli bir geri bildirim metni talep edin.",
        )

    active_client = client or get_client()
    response = None

    for attempt in range(max_retries):
        try:
            response = active_client.models.generate_content(
                model=model,
                contents=f"Analiz edilecek geri bildirim metni:\n\"\"\"{cleaned_text}\"\"\"",
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    response_mime_type="application/json",
                    response_schema=FeedbackAnalysis,
                    temperature=0.1,
                ),
            )
            break
        except Exception as exc:
            if _is_retryable_api_error(exc) and attempt < max_retries - 1:
                wait_seconds = 1.5 * (attempt + 1)
                time.sleep(wait_seconds)
                continue
            raise

    if response is not None:
        if response.parsed is not None and isinstance(response.parsed, FeedbackAnalysis):
            return response.parsed

        if response.text:
            return FeedbackAnalysis.model_validate_json(response.text)

    raise RuntimeError("Modelden geçerli bir yapılandırılmış yanıt alınamadı.")