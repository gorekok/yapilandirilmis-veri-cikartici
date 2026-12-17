# Yapılandırılmış Veri Çıkarıcı ve Raporlayıcı

Serbest metin halindeki müşteri geri bildirimlerini ve CSV kayıtlarını analiz eden; çıktıları **Pydantic** şemasıyla doğrulayan, toplu işleyen ve **CSV / JSON** formatında dışa aktaran **Streamlit** uygulaması.

## Projenin Amacı ve Ne Yapar?

İşletmelerde ve destek süreçlerinde gelen metinler (şikayet, yorum, talep, gürültülü veya kısa girdiler) genellikle dağınık haldedir. Bu proje, ham metinleri standart bir veri şemasına dönüştürerek raporlama ve aksiyon almayı hızlandırır:

- **Şema Doğrulama (`src/schema.py`):** Kategori, duygu durumu, aciliyet, özet ve önerilen aksiyon alanlarını sabit seçenekler ve uzunluk kurallarıyla sınırlar.
- **Çıkarım ve Dayanıklılık (`src/extractor.py`):** Gemini API üzerinden yapılandırılmış çıktı alır, geçici yoğunluk hatalarında (`503` / `429`) otomatik yeniden deneme (`retry`) uygular ve boş/içeriksiz metinleri güvenli şekilde ele alır.
- **Toplu İşleme (`src/batch.py`):** CSV verilerindeki seçili metin sütununu satır satır işler, ilerleme durumunu bildirir ve tek satır hatalarında tüm süreci durdurmadan kayıt tutar.
- **Web Arayüzü (`app.py`):** Tekil metin analizi, toplu CSV analizi, kullanım rehberi ve oturum API anahtarı yönetimi sunar; sonuçları CSV ve JSON olarak indirilebilir hale getirir.

## Arayüz Görselleri

### Tekil Metin Analizi
![Tekil Metin Analizi](screenshots/vericikarici1.png)

### Toplu CSV Analizi
![Toplu CSV Analizi](screenshots/vericikarici2.png)

### API Anahtarı Yönetimi
![API Key Sayfası](screenshots/vericikarici3.png)


## Klasör Yapısı

```text
veri-cikartici/
├── app.py                  # Streamlit arayüzü ve çoklu sayfa akışı
├── src/
│   ├── __init__.py
│   ├── schema.py           # Pydantic veri modeli ve kurallar
│   ├── extractor.py        # Tekil metin analiz ve retry motoru
│   └── batch.py            # DataFrame/CSV toplu işleme modülü
├── data/
│   └── sample_feedbacks.csv# Örnek test ve sınır durumu veri seti
├── .env.example            # Ortam değişkeni şablonu
├── .gitignore              # Gizli ve geçici dosyaların dışlanması
└── requirements.txt        # Python bağımlılıkları

Kurulum ve Çalıştırma
Depoyu klonlayın ve klasöre girin:
git clone <REPO_URL>
cd veri-cikartici

anal ortam oluşturun ve aktifleştirin (Windows PowerShell):
python -m venv venv
venv\Scripts\activate

Bağımlılıkları kurun:
pip install -r requirements.txt

API anahtarını ayarlayın

Uygulamayı başlatın:
python -m streamlit run app.py