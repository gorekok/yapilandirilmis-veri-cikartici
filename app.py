import html
import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from google import genai

from src.batch import process_dataframe
from src.extractor import analyze_feedback

load_dotenv()

APP_TITLE = "Yapılandırılmış Veri Çıkarıcı ve Raporlayıcı"
DEFAULT_MODEL = "gemini-3.5-flash-lite"

st.set_page_config(
    page_title=APP_TITLE,
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Stil
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
        /* ---------- Üst bar / Streamlit kromunu kaldır ---------- */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        [data-testid="stDecoration"],
        [data-testid="stAppDeployButton"],
        [data-testid="stStatusWidget"] {display: none !important;}

        header[data-testid="stHeader"] {background: transparent !important;}

        /* Masaüstünde üst barı tamamen kaldır (mobilde menü düğmesi kalsın) */
        @media (min-width: 992px) {
            header[data-testid="stHeader"],
            [data-testid="stToolbar"] {display: none !important;}

            [data-testid="stSidebarCollapseButton"],
            [data-testid="stSidebarCollapsedControl"],
            [data-testid="stExpandSidebarButton"] {display: none !important;}

            [data-testid="stSidebarHeader"] {
                height: 1.25rem;
                min-height: 1.25rem;
                padding: 0;
            }
        }

        /* ---------- Genel ---------- */
        .stApp {
            background-color: #FFFFFF;
            color: #111827;
        }

        .block-container,
        [data-testid="stMainBlockContainer"] {
            max-width: 1240px;
            padding-top: 2.2rem !important;
            padding-bottom: 3rem !important;
        }

        .page-main-title {
            margin: 0 0 1.5rem 0;
            padding: 0;
            font-size: 2.1rem;
            font-weight: 800;
            color: #0F172A;
            letter-spacing: -0.02em;
            line-height: 1.2;
            text-align: left;
        }

        /* ---------- Sol menü ---------- */
        section[data-testid="stSidebar"] {
            background-color: #111C2D;
            border-right: 1px solid #1E293B;
        }

        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] h4,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] *,
        section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
            color: #E2E8F0;
        }

        section[data-testid="stSidebar"] h3 {
            font-size: 1.45rem;
            font-weight: 700;
            margin-top: 0.4rem;
            padding-bottom: 0.4rem;
        }

        /* Navigasyon bloğu + alt ayırıcı çizgi */
        [data-testid="stSidebarNavSeparator"] {
            border-bottom: 1px solid #263449 !important;
            margin-bottom: 1.4rem;
        }

        [data-testid="stSidebarNavItems"] {
            gap: 0.25rem;
        }

        [data-testid="stSidebarNavLink"] {
            border-radius: 8px;
            padding: 0.55rem 0.75rem;
            margin-bottom: 0.15rem;
            transition: background-color 0.2s ease, transform 0.2s ease;
        }

        [data-testid="stSidebarNavLink"],
        [data-testid="stSidebarNavLink"] * {
            color: #CBD5E1 !important;
            font-weight: 500;
        }

        [data-testid="stSidebarNavLink"]:hover {
            background-color: rgba(255, 255, 255, 0.08);
            transform: translateX(2px);
        }

        [data-testid="stSidebarNavLink"][aria-current="page"] {
            background-color: rgba(255, 255, 255, 0.14);
        }

        [data-testid="stSidebarNavLink"][aria-current="page"],
        [data-testid="stSidebarNavLink"][aria-current="page"] * {
            color: #FFFFFF !important;
            font-weight: 700;
        }

        /* Sidebar giriş alanı */
        section[data-testid="stSidebar"] [data-testid="stTextInputRootElement"],
        section[data-testid="stSidebar"] [data-baseweb="input"],
        section[data-testid="stSidebar"] [data-baseweb="base-input"] {
            background-color: #1C2B45 !important;
            border: 1px solid #33445F !important;
            border-radius: 10px !important;
        }

        section[data-testid="stSidebar"] input {
            color: #F1F5F9 !important;
            -webkit-text-fill-color: #F1F5F9 !important;
            background-color: transparent !important;
        }

        section[data-testid="stSidebar"] input::placeholder {
            color: #7F8EA8 !important;
            -webkit-text-fill-color: #7F8EA8 !important;
        }

        .side-status {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            margin-top: 0.35rem;
            padding: 0.3rem 0.7rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            background-color: rgba(255, 255, 255, 0.07);
            color: #E2E8F0;
        }

        .side-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            display: inline-block;
        }

        .dot-ok {background-color: #34D399;}
        .dot-miss {background-color: #F87171;}

        /* ---------- Kartlar ---------- */
        .prereq-card {
            background-color: #FFF5F5;
            border: 1px solid #FECACA;
            border-left: 4px solid #D1434B;
            border-radius: 12px;
            padding: 0.9rem 1.1rem;
            margin-bottom: 1.4rem;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }

        .prereq-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 18px rgba(15, 23, 42, 0.07);
        }

        .prereq-title {
            font-size: 0.82rem;
            font-weight: 700;
            color: #B91C1C;
            margin-bottom: 0.25rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }

        .prereq-body {
            margin: 0;
            font-size: 0.93rem;
            color: #1F2937;
        }

        .panel-card {
            background-color: #FFFFFF;
            border: 1px solid #E5E7EB;
            border-radius: 16px;
            padding: 1.15rem 1.3rem;
            margin-bottom: 1rem;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
            transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;
        }

        .panel-card:hover {
            transform: translateY(-3px);
            box-shadow: 0 10px 22px rgba(15, 23, 42, 0.08);
            border-color: #CBD5E1;
        }

        .metric-label {
            font-size: 0.85rem;
            font-weight: 600;
            color: #6B7280;
            margin-bottom: 0.4rem;
        }

        .metric-val {
            font-size: 1.7rem;
            font-weight: 700;
            color: #111827;
            line-height: 1.2;
        }

        .metric-bar {
            width: 38px;
            height: 4px;
            border-radius: 999px;
            margin-top: 0.7rem;
            background-color: #CBD5E1;
        }

        .tone-red .metric-val {color: #D1434B;}
        .tone-red .metric-bar {background-color: #D1434B;}
        .tone-amber .metric-val {color: #B45309;}
        .tone-amber .metric-bar {background-color: #F59E0B;}
        .tone-green .metric-val {color: #15803D;}
        .tone-green .metric-bar {background-color: #22C55E;}

        .text-block {
            font-size: 1rem;
            color: #111827;
            line-height: 1.6;
        }

        .col-hint-box {
            background-color: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-left: 4px solid #2563EB;
            border-radius: 10px;
            padding: 0.7rem 0.95rem;
            margin: 0.5rem 0 1rem 0;
            font-size: 0.88rem;
            color: #1E293B;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }

        .col-hint-box:hover {
            transform: translateX(3px);
            box-shadow: 0 6px 14px rgba(15, 23, 42, 0.06);
        }

        /* Nasıl kullanılır adımları */
        .step-card {
            display: flex;
            gap: 1rem;
            align-items: flex-start;
        }

        .step-badge {
            flex: 0 0 auto;
            width: 34px;
            height: 34px;
            border-radius: 10px;
            background-color: #111C2D;
            color: #FFFFFF;
            font-weight: 700;
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .step-title {
            font-size: 1.02rem;
            font-weight: 700;
            color: #0F172A;
            margin-bottom: 0.2rem;
        }

        .step-body {
            color: #374151;
            line-height: 1.65;
            font-size: 0.95rem;
        }

        /* ---------- Sekmeler ---------- */
        button[data-baseweb="tab"],
        button[data-baseweb="tab"] p {
            font-weight: 600;
            color: #D1434B !important;
        }
        [data-testid="stTab"],
        [data-testid="stTab"] * {
            color: #D1434B !important;
            font-weight: 600;
        }

        /* Radyo düğmesi: seçili olmayan daire beyaz */
        [data-testid="stMain"] [data-testid="stRadioOption"]:not(:has(input:checked)) > div > div:first-child {
            background-color: #FFFFFF !important;
            border-color: #94A3B8 !important;
        }

        /* Selectbox açılır listesi */
        [data-testid="stSelectboxVirtualDropdown"] {
            background-color: #FFFFFF !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 10px !important;
        }
        [data-testid="stSelectboxVirtualDropdown"] * {
            color: #111827 !important;
            background-color: transparent !important;
        }
        [data-testid="stSelectboxVirtualDropdown"] [role="option"]:hover,
        [data-testid="stSelectboxVirtualDropdown"] [role="option"][aria-selected="true"] {
            background-color: #F1F5F9 !important;
        }
        div[data-baseweb="tab-highlight"] {background-color: #D1434B !important;}
        div[data-baseweb="tab-border"] {background-color: #E5E7EB !important;}

        /* ---------- Ana alan: giriş alanları beyaz, etiketler kırmızı ---------- */
        [data-testid="stMain"] [data-testid="stWidgetLabel"],
        [data-testid="stMain"] [data-testid="stWidgetLabel"] *,
        [data-testid="stMain"] [data-testid="stRadio"] label,
        [data-testid="stMain"] [data-testid="stRadio"] label * {
            color: #D1434B !important;
            font-weight: 600;
        }

        /* Yeni (data-testid) ve eski (data-baseweb) Streamlit sürümleri için */
        [data-testid="stMain"] [data-testid="stTextAreaRootElement"],
        [data-testid="stMain"] [data-testid="stTextInputRootElement"],
        [data-testid="stMain"] [data-testid="stNumberInputContainer"],
        [data-testid="stMain"] [data-testid="stSelectbox"] [role="group"],
        [data-testid="stMain"] [data-baseweb="textarea"],
        [data-testid="stMain"] [data-baseweb="input"],
        [data-testid="stMain"] [data-baseweb="base-input"],
        [data-testid="stMain"] [data-baseweb="select"] > div {
            background-color: #FFFFFF !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 10px !important;
        }

        [data-testid="stMain"] textarea,
        [data-testid="stMain"] input,
        [data-testid="stMain"] [data-testid="stSelectbox"] [role="group"] *,
        [data-testid="stMain"] [data-baseweb="select"] * {
            color: #111827 !important;
            -webkit-text-fill-color: #111827 !important;
            background-color: transparent !important;
        }

        [data-testid="stMain"] textarea::placeholder,
        [data-testid="stMain"] input::placeholder {
            color: #6B7280 !important;
            -webkit-text-fill-color: #6B7280 !important;
        }

        [data-testid="stMain"] [data-testid="stTextAreaRootElement"]:focus-within,
        [data-testid="stMain"] [data-testid="stTextInputRootElement"]:focus-within,
        [data-testid="stMain"] [data-testid="stSelectbox"] [role="group"]:focus-within,
        [data-testid="stMain"] [data-baseweb="textarea"]:focus-within,
        [data-testid="stMain"] [data-baseweb="select"] > div:focus-within {
            border-color: #D1434B !important;
            box-shadow: 0 0 0 1px #D1434B !important;
        }

        /* Açılır liste (sayfa dışına render edilir) */
        [data-baseweb="popover"] ul[role="listbox"] {background-color: #FFFFFF !important;}
        [data-baseweb="popover"] li[role="option"] {
            color: #111827 !important;
            background-color: #FFFFFF !important;
        }
        [data-baseweb="popover"] li[role="option"]:hover {background-color: #F1F5F9 !important;}

        /* Dosya yükleme alanı */
        [data-testid="stMain"] [data-testid="stFileUploaderDropzone"] {
            background-color: #F8FAFC !important;
            border: 1px dashed #CBD5E1 !important;
            border-radius: 12px !important;
        }
        [data-testid="stMain"] [data-testid="stFileUploaderDropzone"] * {color: #374151 !important;}

        /* ---------- Butonlar ---------- */
        .stButton > button[kind="primary"] {
            background-color: #111C2D;
            color: #FFFFFF;
            border: 1px solid #111C2D;
            border-radius: 8px;
            font-weight: 600;
            padding: 0.45rem 1.1rem;
            transition: all 0.2s ease;
        }

        .stButton > button[kind="primary"]:hover {
            background-color: #D1434B;
            border-color: #D1434B;
            color: #FFFFFF;
            transform: translateY(-2px);
            box-shadow: 0 6px 14px rgba(209, 67, 75, 0.24);
        }

        .stButton > button[kind="secondary"],
        .stButton > button[kind="secondary"] * {
            background-color: #1F2937 !important;
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
            border: 1px solid #374151 !important;
            border-radius: 8px;
            font-weight: 600;
            transition: all 0.2s ease;
        }

        .stButton > button[kind="secondary"]:hover,
        .stButton > button[kind="secondary"]:hover * {
            background-color: #B91C1C !important;
            border-color: #B91C1C !important;
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
            transform: translateY(-2px);
        }

        .stDownloadButton > button {
            background-color: #FFFFFF;
            color: #111827;
            border: 1px solid #D1D5DB;
            border-radius: 8px;
            font-weight: 600;
            transition: all 0.2s ease;
        }

        .stDownloadButton > button:hover {
            border-color: #111C2D;
            background-color: #F9FAFB;
            transform: translateY(-2px);
            box-shadow: 0 6px 14px rgba(15, 23, 42, 0.08);
        }
    </style>
    """,
    unsafe_allow_html=True,
)

try:
    _is_dark_theme = st.context.theme.type == "dark"
except Exception:
    _is_dark_theme = False

if _is_dark_theme:
    st.markdown(
        """
        <style>
            [data-testid="stDataFrame"] {filter: invert(1) hue-rotate(180deg);}
        </style>
        """,
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# Oturum durumu ve yardımcılar
# ---------------------------------------------------------------------------
if "model_name" not in st.session_state:
    st.session_state.model_name = DEFAULT_MODEL

# Kutu varsayılan olarak boş başlar; böylece senin .env anahtarın arayüzde görünmez.
if "session_api_key" not in st.session_state:
    st.session_state.session_api_key = ""


def esc(value) -> str:
    """Model çıktısını HTML'e gömmeden önce kaçışla."""
    return html.escape(str(value))


def get_model() -> str:
    return (st.session_state.model_name or "").strip() or DEFAULT_MODEL


def resolve_api_key() -> str:
    """Önce oturumda girilen anahtarı, boşsa .env / ortam anahtarını döndürür."""
    session_key = (st.session_state.session_api_key or "").strip()
    if session_key:
        return session_key
    return (os.getenv("GEMINI_API_KEY") or "").strip()


def api_key_ready() -> bool:
    return bool(resolve_api_key())


def get_active_client() -> genai.Client:
    key = resolve_api_key()
    if not key:
        raise ValueError(
            "GEMINI_API_KEY bulunamadı. API Key sayfasından anahtarınızı girin veya .env dosyasına tanımlayın."
        )
    return genai.Client(api_key=key)


def show_df(df: pd.DataFrame) -> None:
    """Streamlit sürümleri arasında uyumlu tablo gösterimi."""
    try:
        st.dataframe(df, width="stretch")
    except TypeError:
        st.dataframe(df, use_container_width=True)


def urgency_tone(value: str) -> str:
    s = str(value).lower()
    if "yüksek" in s or "high" in s or "acil" in s:
        return "red"
    if "orta" in s or "medium" in s:
        return "amber"
    if "düşük" in s or "low" in s:
        return "green"
    return "neutral"


def sentiment_tone(value: str) -> str:
    s = str(value).lower()
    if "olumsuz" in s or "negatif" in s or "negative" in s:
        return "red"
    if "olumlu" in s or "pozitif" in s or "positive" in s:
        return "green"
    return "neutral"


def metric_card(label: str, value: str, tone: str = "neutral") -> str:
    return f"""
        <div class="panel-card tone-{tone}">
            <div class="metric-label">{esc(label)}</div>
            <div class="metric-val">{esc(value)}</div>
            <div class="metric-bar"></div>
        </div>
    """


# ---------------------------------------------------------------------------
# Sayfalar
# ---------------------------------------------------------------------------
def page_panel() -> None:
    st.markdown(
        """
        <div class="prereq-card">
            <div class="prereq-title">Başlamadan önce</div>
            <p class="prereq-body">API Key sayfasından kendi anahtarınızı girebilir veya .env dosyasında GEMINI_API_KEY tanımlayabilirsiniz. Toplu işlemlerde her satır şema kurallarıyla doğrulanır.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_single, tab_batch = st.tabs(["Tekil Metin Analizi", "Toplu CSV Analizi"])

    # ------------------------- Tekil analiz -------------------------
    with tab_single:
        st.subheader("Tekil Metin Analizi")
        sample_text = st.text_area(
            "Analiz edilecek metni girin",
            value="Siparişim 3 gündür kargoda bekliyor, kutu da ezik gelmiş. Acil iade istiyorum.",
            height=120,
        )

        if st.button("Tekil Metni Analiz Et", type="primary"):
            if not sample_text.strip():
                st.warning("Lütfen analiz etmek için bir metin girin.")
            else:
                with st.spinner("Metin analiz ediliyor ve şema kurallarıyla doğrulanıyor..."):
                    try:
                        client = get_active_client()
                        result = analyze_feedback(
                            text=sample_text,
                            client=client,
                            model=get_model(),
                        )
                        data_dict = result.model_dump()

                        c1, c2, c3 = st.columns(3)
                        with c1:
                            st.markdown(
                                metric_card("Kategori", data_dict["category"]),
                                unsafe_allow_html=True,
                            )
                        with c2:
                            st.markdown(
                                metric_card(
                                    "Duygu Durumu",
                                    data_dict["sentiment"],
                                    sentiment_tone(data_dict["sentiment"]),
                                ),
                                unsafe_allow_html=True,
                            )
                        with c3:
                            st.markdown(
                                metric_card(
                                    "Aciliyet",
                                    data_dict["urgency"],
                                    urgency_tone(data_dict["urgency"]),
                                ),
                                unsafe_allow_html=True,
                            )

                        st.markdown(
                            f"""
                            <div class="panel-card">
                                <div class="metric-label">Özet</div>
                                <div class="text-block">{esc(data_dict["summary"])}</div>
                            </div>
                            <div class="panel-card">
                                <div class="metric-label">Önerilen Aksiyon</div>
                                <div class="text-block">{esc(data_dict["recommended_action"])}</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                        json_str = json.dumps(data_dict, ensure_ascii=False, indent=2)
                        st.markdown("**Doğrulanmış JSON Çıktısı**")
                        st.code(json_str, language="json")

                        st.download_button(
                            label="JSON İndir",
                            data=json_str.encode("utf-8"),
                            file_name="tekil_analiz_sonucu.json",
                            mime="application/json",
                        )
                    except Exception as exc:
                        st.error(f"Analiz sırasında hata oluştu: {exc}")

    # ------------------------- Toplu analiz -------------------------
    with tab_batch:
        st.subheader("Toplu CSV Analizi")

        data_source = st.radio(
            "Veri kaynağı seçin",
            ["Hazır Örnek Veri (data/sample_feedbacks.csv)", "Kendi CSV Dosyamı Yükle"],
            horizontal=True,
        )

        df_input: pd.DataFrame | None = None

        if data_source == "Hazır Örnek Veri (data/sample_feedbacks.csv)":
            try:
                df_input = pd.read_csv("data/sample_feedbacks.csv")
            except Exception as exc:
                st.error(f"Örnek veri okunamadı: {exc}")
        else:
            uploaded_file = st.file_uploader("CSV dosyası seçin", type=["csv"])
            if uploaded_file is not None:
                try:
                    df_input = pd.read_csv(uploaded_file)
                except Exception as exc:
                    st.error(f"Yüklenen CSV okunamadı: {exc}")

        if df_input is not None and not df_input.empty:
            st.markdown("**Girdi Önizleme**")
            show_df(df_input.head(10))

            default_idx = (
                list(df_input.columns).index("text") if "text" in df_input.columns else 0
            )
            text_col = st.selectbox(
                "Analiz edilecek metin sütununu seçin",
                options=list(df_input.columns),
                index=default_idx,
            )

            non_null_vals = df_input[text_col].dropna()
            first_sample = str(non_null_vals.iloc[0]) if not non_null_vals.empty else "Boş"
            st.markdown(
                f"""
                <div class="col-hint-box">
                    <strong>Seçili Sütun ({esc(text_col)}) İlk Örnek:</strong> {esc(first_sample[:140])}
                </div>
                """,
                unsafe_allow_html=True,
            )

            if st.button("Toplu Analizi Başlat", type="primary"):
                progress_bar = st.progress(0, text="İşlem başlatılıyor...")
                status_text = st.empty()

                def update_progress(current: int, total: int) -> None:
                    ratio = current / total if total else 1.0
                    progress_bar.progress(ratio, text=f"İşlenen satır: {current} / {total}")
                    status_text.caption(f"%{int(ratio * 100)} tamamlandı")

                try:
                    client = get_active_client()
                    result_df = process_dataframe(
                        df=df_input,
                        text_column=text_col,
                        model=get_model(),
                        client=client,
                        progress_callback=update_progress,
                    )
                    st.success("Toplu analiz tamamlandı.")
                    show_df(result_df)

                    csv_bytes = result_df.to_csv(index=False).encode("utf-8-sig")
                    json_records = json.dumps(
                        result_df.to_dict(orient="records"),
                        ensure_ascii=False,
                        indent=2,
                    ).encode("utf-8")

                    dl1, dl2 = st.columns(2)
                    with dl1:
                        st.download_button(
                            label="Sonuçları CSV Olarak İndir",
                            data=csv_bytes,
                            file_name="analiz_sonuclari.csv",
                            mime="text/csv",
                        )
                    with dl2:
                        st.download_button(
                            label="Sonuçları JSON Olarak İndir",
                            data=json_records,
                            file_name="analiz_sonuclari.json",
                            mime="application/json",
                        )
                except Exception as exc:
                    st.error(f"Toplu işlem sırasında hata oluştu: {exc}")


def page_how_to() -> None:
    steps = [
        (
            "API Anahtarını Hazırlayın",
            "Siteye giren kullanıcılar sol menüdeki <strong>API Key</strong> ekranından kendi anahtarlarını "
            "oturuma girebilir; yerel geliştirmede ise proje kök dizinindeki <code>.env</code> dosyasına "
            "<code>GEMINI_API_KEY</code> tanımlayabilirsiniz.",
        ),
        (
            "Tekil veya Toplu Analiz Seçin",
            "<strong>Panel</strong> sayfasında tek bir metni analiz edebilir ya da hazır örnek veriyi / kendi CSV "
            "dosyanızı yükleyip analiz edilecek metin sütununu seçebilirsiniz.",
        ),
        (
            "Şema Doğrulama ve Dışa Aktarma",
            "Her çıktı kategori, duygu durumu, aciliyet, özet ve önerilen aksiyon alanlarıyla şemaya göre "
            "doğrulanır. Sonuçları <strong>CSV</strong> veya <strong>JSON</strong> olarak indirebilirsiniz.",
        ),
    ]

    cards = "".join(
        f"""
        <div class="panel-card step-card">
            <div class="step-badge">{i}</div>
            <div>
                <div class="step-title">{title}</div>
                <div class="step-body">{body}</div>
            </div>
        </div>
        """
        for i, (title, body) in enumerate(steps, start=1)
    )
    st.markdown(cards, unsafe_allow_html=True)


def page_api_key() -> None:
    env_exists = Path(".env").exists()
    env_has_key = bool((os.getenv("GEMINI_API_KEY") or "").strip())
    session_has_key = bool((st.session_state.session_api_key or "").strip())

    s1, s2, s3 = st.columns(3)
    with s1:
        st.markdown(
            metric_card(
                "Oturum Anahtarı",
                "Girildi" if session_has_key else "Boş",
                "green" if session_has_key else "amber",
            ),
            unsafe_allow_html=True,
        )
    with s2:
        st.markdown(
            metric_card(
                ".env Dosyası",
                "Mevcut" if env_exists else "Bulunamadı",
                "green" if env_exists else "red",
            ),
            unsafe_allow_html=True,
        )
    with s3:
        st.markdown(
            metric_card(
                "Ortam Anahtarı",
                "Tanımlı" if env_has_key else "Tanımlı Değil",
                "green" if env_has_key else "red",
            ),
            unsafe_allow_html=True,
        )

    st.markdown(
        """
        <div class="panel-card">
            <div class="metric-label" style="color:#111827;font-size:0.95rem;">Oturum API Anahtarı</div>
            <div style="color:#4B5563;font-size:0.9rem;line-height:1.6;">
                Dış kullanıcıların <code>.env</code> dosyasına erişmesine gerek yoktur; kendi anahtarlarını bu alana
                girip uygulamayı doğrudan kullanabilirler. Girilen değer yalnızca bu tarayıcı oturumunda tutulur ve
                diske kaydedilmez.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    entered_key = st.text_input(
        "GEMINI_API_KEY",
        value=st.session_state.session_api_key,
        type="password",
        placeholder="Kendi Gemini API anahtarınızı girin",
    )

    b1, b2 = st.columns([1, 1])
    with b1:
        if st.button("Anahtarı Oturuma Uygula", type="primary"):
            st.session_state.session_api_key = entered_key.strip()
            if st.session_state.session_api_key:
                st.toast("API anahtarı mevcut oturum için uygulandı.")
            else:
                st.toast("Oturum anahtarı boş bırakıldı; varsa ortam anahtarı kontrol edilir.")
            st.rerun()
    with b2:
        if st.button("Oturum Anahtarını Temizle"):
            st.session_state.session_api_key = ""
            st.toast("Oturum anahtarı temizlendi.")
            st.rerun()


# ---------------------------------------------------------------------------
# Navigasyon + sol menü + başlık
# ---------------------------------------------------------------------------
pg = st.navigation(
    [
        st.Page(page_panel, title="Panel", icon=":material/dashboard:", default=True),
        st.Page(
            page_how_to,
            title="Nasıl Kullanılır",
            icon=":material/menu_book:",
            url_path="nasil-kullanilir",
        ),
        st.Page(
            page_api_key,
            title="API Key",
            icon=":material/key:",
            url_path="api-key",
        ),
    ]
)

with st.sidebar:
    st.markdown("### :material/tune: Ayarlar")
    st.text_input(
        "Model Adı",
        key="model_name",
        placeholder=f"örn. {DEFAULT_MODEL}",
    )

    ready = api_key_ready()
    st.markdown(
        f"""
        <div class="side-status">
            <span class="side-dot {'dot-ok' if ready else 'dot-miss'}"></span>
            API anahtarı: {'Hazır' if ready else 'Eksik'}
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown(f'<h1 class="page-main-title">{APP_TITLE}</h1>', unsafe_allow_html=True)

pg.run()