import os
import streamlit as st
import json
import requests
from dotenv import load_dotenv
from PIL import Image
import google.generativeai as genai

# 1. Konfigurasi Halaman Web Streamlit
st.set_page_config(
    page_title="AI Social Media Caption Generator", 
    page_icon="✍️", 
    layout="centered"
)

# Kustomisasi CSS untuk Desain Premium, Estetik & Terstruktur
st.markdown("""
<style>
    .main-header {
        font-size: 2.8rem;
        font-weight: 800;
        background: linear-gradient(135deg, #FF4B4B, #FF8F00);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.15rem;
        color: #7f8c8d;
        text-align: center;
        margin-bottom: 2rem;
    }
    .step-header {
        font-size: 1.4rem;
        font-weight: 700;
        color: #2c3e50;
        margin-top: 1.8rem;
        margin-bottom: 0.8rem;
        border-left: 5px solid #FF4B4B;
        padding-left: 10px;
    }
    .caption-card {
        padding: 22px;
        border-radius: 12px;
        background-color: #f8f9fa;
        border: 1px solid #e9ecef;
        margin-top: 1.5rem;
        box-shadow: 0 4px 6px rgba(0,0,0,0.02);
    }
    .caption-title {
        font-size: 1.25rem;
        font-weight: 700;
        color: #FF4B4B;
        margin-bottom: 0.8rem;
    }
    .caption-header-text {
        font-size: 1.2rem;
        font-weight: 800;
        color: #2c3e50;
        margin-bottom: 0.5rem;
        font-family: sans-serif;
    }
    .caption-body-text {
        font-size: 1.05rem;
        color: #34495e;
        line-height: 1.6;
        margin-bottom: 0.8rem;
        white-space: pre-wrap;
        font-family: sans-serif;
    }
    .caption-hashtag-text {
        font-size: 0.95rem;
        color: #3498db;
        font-weight: 600;
        margin-bottom: 0.8rem;
        font-family: sans-serif;
    }
    .stButton>button {
        border-radius: 8px;
        font-weight: 600;
        height: 3rem;
        font-size: 1.1rem;
        transition: all 0.3s ease;
        background-color: #FF4B4B;
        color: white;
        border: none;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 15px rgba(255, 75, 75, 0.3);
        background-color: #e04141;
        color: white;
    }
    div[data-testid="stTextArea"] label {
        color: #888888 !important;
        font-size: 0.9rem;
        font-weight: normal;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-header">✍️ AI Caption Generator</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Buat caption sosial media premium berdasarkan Gambar atau Musik Anda secara instan!</div>', unsafe_allow_html=True)

# 2. Muat API Key dari .env
load_dotenv()
api_key_gemini = os.getenv("GEMINI_API_KEY")
api_key_groq = os.getenv("GROQ_API_KEY")
api_key_openrouter = os.getenv("OPENROUTER_API_KEY")

if api_key_gemini:
    genai.configure(api_key=api_key_gemini)

# Inisialisasi session state agar hasil generasi tetap bertahan di layar
if "generated_data" not in st.session_state:
    st.session_state.generated_data = None
if "model_used" not in st.session_state:
    st.session_state.model_used = None
if "last_file_name" not in st.session_state:
    st.session_state.last_file_name = None
if "last_platform" not in st.session_state:
    st.session_state.last_platform = None
if "custom_prompt_val" not in st.session_state:
    st.session_state.custom_prompt_val = ""

# =========================================================================
# 🧠 AI GENERATORS & FALLBACK
# =========================================================================
def panggil_gemini_teks(prompt):
    model = genai.GenerativeModel('gemini-2.5-flash')
    response = model.generate_content(prompt)
    return response.text, "🧠 Gemini 2.5 Flash"

def panggil_groq(prompt):
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise ValueError("Key Groq tidak dikonfigurasi")
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7
    }
    response = requests.post(url, json=payload, headers=headers)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"], "⚡ Groq LPU (Llama-3.3)"

def panggil_openrouter(prompt):
    key = os.getenv("OPENROUTER_API_KEY")
    if not key:
        raise ValueError("Key OpenRouter tidak dikonfigurasi")
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://localhost:8501",
        "X-Title": "AI Caption Generator"
    }
    payload = {
        "model": "google/gemini-2.0-flash-lite-preview-02-05:free",
        "messages": [{"role": "user", "content": prompt}]
    }
    response = requests.post(url, json=payload, headers=headers)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"], "🌐 OpenRouter (AI Hybrid)"

def panggil_gemini_cadangan(prompt):
    model = genai.GenerativeModel('gemini-2.5-pro')
    response = model.generate_content(prompt)
    return response.text, "🚀 Gemini 2.5 Pro (Cadangan Akhir)"

def panggil_gemini_multimodal(prompt, file_bytes, mime_type):
    model = genai.GenerativeModel('gemini-2.5-flash')
    part = genai.protos.Part(inline_data=genai.protos.Blob(mime_type=mime_type, data=file_bytes))
    response = model.generate_content([prompt, part])
    return response.text, "🧠 Gemini 2.5 Flash (Multimodal)"

def panggil_ai_teks_dengan_fallback(prompt):
    try: return panggil_gemini_teks(prompt)
    except Exception: pass
    try: return panggil_groq(prompt)
    except Exception: pass
    try: return panggil_openrouter(prompt)
    except Exception: pass
    try: return panggil_gemini_cadangan(prompt)
    except Exception as e:
        st.error(f"❌ Seluruh layanan AI sedang sibuk. Error: {e}")
        st.stop()

def get_mime_type(file_name):
    ext = os.path.splitext(file_name)[1].lower()
    if ext == ".png": return "image/png"
    elif ext in [".jpg", ".jpeg"]: return "image/jpeg"
    elif ext == ".webp": return "image/webp"
    elif ext == ".mp3": return "audio/mp3"
    elif ext == ".wav": return "audio/wav"
    elif ext == ".m4a": return "audio/m4a"
    elif ext == ".ogg": return "audio/ogg"
    return "application/octet-stream"

# =========================================================================
# ⚙️ TAMPILAN DASHBOARD UTAMA
# =========================================================================

# LANGKAH 1: UPLOAD DATA
st.markdown('<div class="step-header">Langkah 1: Unggah Data (Gambar / Musik)</div>', unsafe_allow_html=True)
uploaded_file = st.file_uploader(
    "Seret & lepas gambar atau file musik Anda di sini...", 
    type=["png", "jpg", "jpeg", "webp", "mp3", "wav", "m4a", "ogg"],
    label_visibility="collapsed"
)

# Deteksi perubahan berkas unggahan untuk me-reset hasil sebelumnya secara otomatis
uploaded_file_name = uploaded_file.name if uploaded_file else None
if uploaded_file_name != st.session_state.last_file_name:
    st.session_state.generated_data = None
    st.session_state.model_used = None
    st.session_state.last_file_name = uploaded_file_name

if uploaded_file is not None:
    mime_type = get_mime_type(uploaded_file.name)
    is_image = "image" in mime_type
    
    col_pre_1, col_pre_2 = st.columns([2, 3])
    with col_pre_1:
        st.markdown("**Pratinjau Media:**")
        if is_image:
            st.image(uploaded_file, use_container_width=True)
        else:
            st.audio(uploaded_file)
    with col_pre_2:
        st.markdown("**Detail Berkas:**")
        st.info(f"📄 Nama: {uploaded_file.name}\n\n📁 Tipe: {mime_type}\n\n💾 Ukuran: {uploaded_file.size / 1024:.1f} KB")

# LANGKAH 2: PILIH PLATFORM & PROMPT CUSTOM
st.markdown('<div class="step-header">Langkah 2: Pilih Platform & Masukkan Petunjuk Kustom</div>', unsafe_allow_html=True)
platform = st.selectbox(
    "Pilih Platform Sosial Media", 
    ["Instagram", "Facebook", "TikTok", "Twitter/X", "LinkedIn", "Semua Platform"]
)

# Templat petunjuk bawaan (default prompts) berdasarkan platform
DEFAULT_PROMPTS = {
    "Instagram": "Gaya estetik, tone santai, gunakan beberapa emoji yang relevan, sertakan hashtag populer seputar foto/musik ini.",
    "Facebook": "Gaya bercerita (storytelling) yang hangat, tone ramah dan mengundang diskusi, gunakan beberapa emoji, sertakan hashtag relevan.",
    "TikTok": "Gaya kekinian dan ekspresif, tone kasual, gunakan kalimat pembuka (hook) yang mencuri perhatian, gunakan banyak emoji dan hashtag viral.",
    "Twitter/X": "Gaya singkat dan padat, tone informatif atau opini menarik, batasi panjang kalimat agar muat 280 karakter, gunakan 1-2 hashtag.",
    "LinkedIn": "Gaya profesional dan edukatif, tone formal/inspiratif, buat paragraf terstruktur, gunakan emoji sewajarnya, sertakan 3-5 hashtag profesional.",
    "Semua Platform": "Gaya menarik dan universal, tone santai tapi sopan, gunakan emoji sewajarnya, sertakan hashtag umum yang relevan."
}

# Jika platform berubah, perbarui nilai templat petunjuk di session state
if platform != st.session_state.last_platform:
    st.session_state.custom_prompt_val = DEFAULT_PROMPTS[platform]
    st.session_state.last_platform = platform

user_style_prompt = st.text_area(
    "Tuliskan Petunjuk Kustom (Tentukan model seperti apa, gaya seperti apa, tone seperti apa, ada emot/tidak, dan hastagnya apa):",
    value=st.session_state.custom_prompt_val,
    height=100
)

# Simpan hasil ketikan pengguna ke session state agar tidak hilang saat re-run komponen lain
st.session_state.custom_prompt_val = user_style_prompt

# LANGKAH 3: PILIH BAHASA
st.markdown('<div class="step-header">Langkah 3: Pilih Bahasa</div>', unsafe_allow_html=True)
language = st.selectbox(
    "Pilih Bahasa untuk Caption", 
    [
        "Bahasa Indonesia", 
        "English", 
        "Jerman (German)", 
        "Prancis (French)", 
        "Spanyol (Spanish)", 
        "Jepang (Japanese)",
        "China (Chinese)",
        "Korea (Korean)",
        "Jawa", 
        "Sunda", 
        "Campuran (Indo-Inggris)"
    ],
    label_visibility="collapsed"
)

# LANGKAH 4: JUMLAH CAPTION (TOMBOL + / -)
st.markdown('<div class="step-header">Langkah 4: Pilih Jumlah Caption</div>', unsafe_allow_html=True)
count = st.number_input(
    "Tentukan jumlah caption yang dihasilkan (Gunakan tombol +/- di samping kanan)", 
    min_value=1, 
    max_value=10, 
    value=3, 
    step=1,
    label_visibility="collapsed"
)

# GENERATE
st.markdown(" ")
if st.button("🚀 Mulai Hasilkan Caption (Generate)", use_container_width=True):
    prompt = f"""
Anda adalah pakar pemasaran digital, copywriter profesional, dan asisten kreatif pembuat caption sosial media.

Tugas Anda adalah menulis rekomendasi caption yang menarik dan relevan berdasarkan media yang diberikan (gambar/audio) serta parameter di bawah:
- Platform Sosial Media: {platform}
- Bahasa: {language}
- Jumlah Pilihan: Hasilkan tepat {count} variasi caption yang unik.

PANDUAN MODEL, GAYA, TONE, EMOJI, DAN HASHTAG DARI PENGGUNA:
{user_style_prompt if user_style_prompt else "Gunakan gaya standar yang menarik, sertakan emoji yang relevan, dan tambahkan hashtag populer."}

FORMAT OUTPUT:
Berikan tepat {count} opsi caption yang siap disalin. Gunakan format JSON terstruktur agar mudah di-parse dan ditampilkan ke pengguna. Format JSON harus berupa objek dengan key "captions" yang berisi list objek, di mana setiap objek memiliki key:
- "option_number": nomor urut opsi (integer)
- "header": Kalimat pembuka atau judul (headline) yang menarik. Jika pengguna meminta tanpa judul/headline (misal: 'tanpa judul', 'tanpa headline'), beri nilai string kosong (""). (string)
- "caption": Deskripsi atau isi utama caption (string)
- "hashtag": Tagar/hashtags yang relevan di bagian akhir (string)

Contoh format output JSON yang harus Anda hasilkan (JANGAN menghasilkan teks lain selain JSON yang valid ini):
{{
  "captions": [
    {{
      "option_number": 1,
      "header": "🌅 MENJEMPUT SENJA DI BROMO",
      "caption": "Tidak ada yang lebih indah daripada menikmati udara dingin gunung ditemani pemandangan matahari terbit bersama sahabat terbaik.",
      "hashtag": "#bromo #sunrise #travelindonesia"
    }}
  ]
}}

Pastikan JSON yang Anda hasilkan valid dan tidak ada teks pendahuluan or penutup. Hanya berikan raw JSON.
"""

    with st.spinner("✍️ AI sedang menganalisis media dan menyusun caption..."):
        try:
            bot_response = ""
            model_digunakan = ""
            
            if uploaded_file is not None:
                # Multimodal
                file_bytes = uploaded_file.read()
                uploaded_file.seek(0)
                bot_response, model_digunakan = panggil_gemini_multimodal(prompt, file_bytes, mime_type)
            else:
                # Text-only
                prompt_no_media = prompt + f"\n\n(Catatan: Tidak ada media yang diunggah. Hasilkan caption berdasarkan instruksi konteks pengguna saja)"
                bot_response, model_digunakan = panggil_ai_teks_dengan_fallback(prompt_no_media)
            
            # Bersihkan response jika ada markdown block ```json
            cleaned_response = bot_response.strip()
            if cleaned_response.startswith("```json"):
                cleaned_response = cleaned_response[7:]
            if cleaned_response.endswith("```"):
                cleaned_response = cleaned_response[:-3]
            cleaned_response = cleaned_response.strip()
            
            # Parse JSON
            try:
                data = json.loads(cleaned_response)
                captions = data.get("captions", [])
                
                # Simpan ke session state dan muat ulang halaman
                st.session_state.generated_data = {"type": "json", "captions": captions}
                st.session_state.model_used = model_digunakan
                st.rerun()
            except Exception as json_err:
                # Fallback jika model gagal mengeluarkan JSON valid, simpan raw text
                st.session_state.generated_data = {"type": "raw", "text": bot_response}
                st.session_state.model_used = model_digunakan
                st.rerun()
                
        except Exception as e:
            st.error(f"Terjadi kesalahan saat memproses permintaan: {e}")

# =========================================================================
# ✨ HASIL REKOMENDASI CAPTION (DI-RENDER DARI SESSION STATE)
# =========================================================================
if st.session_state.generated_data:
    st.markdown('<div class="step-header">✨ Hasil Rekomendasi Caption</div>', unsafe_allow_html=True)
    st.caption(f"🤖 Dihasilkan oleh: {st.session_state.model_used}")
    
    gen_data = st.session_state.generated_data
    if gen_data["type"] == "json":
        for cap in gen_data["captions"]:
            num = cap.get("option_number", 1)
            header = cap.get("header", "")
            caption_body = cap.get("caption", "")
            hashtag = cap.get("hashtag", "")
            
            # Tampilkan judul secara kondisional jika tidak kosong
            header_html = f'<div class="caption-header-text">{header}</div>' if header.strip() else ''
            
            st.markdown(f"""
            <div class="caption-card">
                <div class="caption-title">Pilihan {num}</div>
                {header_html}
                <div class="caption-body-text">{caption_body}</div>
                <div class="caption-hashtag-text">{hashtag}</div>
            </div>
            """, unsafe_allow_html=True)
            
            # Gabungkan elemen yang terisi untuk disalin
            copy_parts = []
            if header.strip():
                copy_parts.append(header.strip())
            if caption_body.strip():
                copy_parts.append(caption_body.strip())
            if hashtag.strip():
                copy_parts.append(hashtag.strip())
            
            full_copy_text = "\n\n".join(copy_parts)
            st.code(full_copy_text, language="")
    else:
        # Tampilkan raw text
        st.markdown(gen_data["text"])
