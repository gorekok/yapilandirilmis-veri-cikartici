from typing import Callable
import pandas as pd
from google import genai

from src.extractor import analyze_feedback, get_client


def process_dataframe(
    df: pd.DataFrame,
    text_column: str,
    model: str = "gemini-3.5-flash-lite",
    client: genai.Client | None = None,
    progress_callback: Callable[[int, int], None] | None = None,
) -> pd.DataFrame:
    """DataFrame içindeki metinleri toplu analiz edip sonuç sütunlarını ekler."""
    if text_column not in df.columns:
        raise ValueError(f"'{text_column}' sütunu veri setinde bulunamadı.")

    active_client = client or get_client()
    rows: list[dict[str, str]] = []
    total_rows = len(df)

    for idx, (_, row) in enumerate(df.iterrows()):
        raw_value = row[text_column]
        text_value = "" if pd.isna(raw_value) else str(raw_value)

        try:
            result = analyze_feedback(
                text=text_value,
                client=active_client,
                model=model,
            )
            rows.append(
                {
                    "category": result.category,
                    "sentiment": result.sentiment,
                    "urgency": result.urgency,
                    "summary": result.summary,
                    "recommended_action": result.recommended_action,
                    "status": "Başarılı",
                }
            )
        except Exception as exc:
            rows.append(
                {
                    "category": "Diğer",
                    "sentiment": "Nötr",
                    "urgency": "Düşük",
                    "summary": "Bu satır işlenirken bir hata oluştu.",
                    "recommended_action": f"Satırı manuel inceleyin. Hata: {exc}",
                    "status": "Hata",
                }
            )

        if progress_callback is not None:
            progress_callback(idx + 1, total_rows)

    result_df = pd.DataFrame(rows, index=df.index)
    return pd.concat([df.reset_index(drop=True), result_df.reset_index(drop=True)], axis=1)