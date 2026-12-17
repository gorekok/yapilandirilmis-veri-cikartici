from typing import Literal
from pydantic import BaseModel, Field


class FeedbackAnalysis(BaseModel):
    category: Literal[
        "Kargo ve Teslimat",
        "Ürün Kalitesi",
        "Fatura ve Ödeme",
        "Hesap ve Uygulama",
        "İade ve İptal",
        "Diğer",
    ] = Field(description="Geri bildirimin ait olduğu ana kategori.")

    sentiment: Literal["Pozitif", "Nötr", "Negatif"] = Field(
        description="Metindeki genel duygu durumu."
    )

    urgency: Literal["Düşük", "Orta", "Yüksek"] = Field(
        description="Sorunun çözüm aciliyeti. Acil iade, hasar, erişim engeli veya finansal mağduriyet varsa Yüksek seç."
    )

    summary: str = Field(
        min_length=5,
        max_length=240,
        description="Geri bildirimin kısa ve net tek cümlelik özeti.",
    )

    recommended_action: str = Field(
        min_length=5,
        max_length=240,
        description="Destek ekibinin bu girdi için atması gereken somut sonraki adım.",
    )