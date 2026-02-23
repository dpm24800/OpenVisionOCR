import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
import numpy as np
import easyocr
from streamlit_cropper import st_cropper
from deep_translator import GoogleTranslator
import pandas as pd
from datetime import datetime

# --- Page Configuration ---
st.set_page_config(page_title="OpenVisionOCR", layout="wide", page_icon="")

# --- Initialize Session State for History ---
if 'ocr_history' not in st.session_state:
    st.session_state.ocr_history = []

# --- Custom UI Styling ---
st.markdown("""
    <style>
    .stButton>button { border-radius: 20px; font-weight: bold; border: 2px solid #FF4B4B; height: 3em; }
    .stDownloadButton>button { border-radius: 20px; width: 100%; }
    .main-title { text-align: center; color: #FF4B4B; margin-bottom: 20px; }
    </style>
    """, unsafe_allow_html=True)

# --- Load OCR Engine (Hindi, Nepali, English) ---
@st.cache_resource
def load_ocr():
    return easyocr.Reader(['hi', 'ne', 'en'])

reader = load_ocr()

# --- JavaScript Copy Button Component ---
def render_copy_button(text, label, btn_id, color="#FF4B4B"):
    # Escape characters to prevent JavaScript errors
    safe_text = text.replace("\\", "\\\\").replace("`", "\\`").replace("$", "\\$").replace("\n", "\\n").replace('"', '\\"')
    html_code = f"""
        <div style="margin-bottom: 10px;">
            <button id="{btn_id}" style="background-color: {color}; color: white; border: none; padding: 12px; border-radius: 10px; cursor: pointer; width: 100%; font-weight: bold; font-family: sans-serif; transition: 0.3s;">
                📋 {label}
            </button>
        </div>
        <script>
            document.getElementById('{btn_id}').onclick = function() {{
                navigator.clipboard.writeText(`{safe_text}`).then(() => {{
                    const btn = document.getElementById('{btn_id}');
                    const originalText = btn.innerText;
                    btn.innerText = '✅ Copied!';
                    btn.style.backgroundColor = '#28a745';
                    setTimeout(() => {{ 
                        btn.innerText = originalText; 
                        btn.style.backgroundColor = '{color}';
                    }}, 2000);
                }});
            }};
        </script>
    """
    components.html(html_code, height=55)

# --- App Header ---
st.markdown("<h1 class='main-title'>OpenVisionOCR</h1>", unsafe_allow_html=True)

uploaded = st.file_uploader("Upload Image", type=["jpg", "jpeg", "png"])

if uploaded:
    img = Image.open(uploaded)
    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("1. Region Selection")
        select_all = st.checkbox("Select All (Full Image Scan)")
        
        if not select_all:
            # Interactive "Google Lens" Style Cropper
            cropped_img = st_cropper(img, realtime_update=True, box_color='#FF4B4B', aspect_ratio=None)
        else:
            cropped_img = img
            st.image(img, caption="Full Image Mode", use_container_width=True)
        
    with col2:
        st.subheader("2. OCR & Translation")
        
        target_lang = st.selectbox("Translate Result To:", 
                                  options=["None", "English", "Nepali", "Hindi"])
        
        lang_codes = {"English": "en", "Nepali": "ne", "Hindi": "hi"}

        if st.button("Process & Scan"):
            with st.spinner("Extracting text..."):
                # Run OCR
                img_np = np.array(cropped_img)
                results = reader.readtext(img_np)
                ocr_text = " ".join([res[1] for res in results])
                
                if ocr_text:
                    # OCR Output and Copy
                    st.markdown("### 📝 Scanned Text")
                    st.text_area("Original Output:", value=ocr_text, height=120, key="ocr_area")
                    render_copy_button(ocr_text, "Copy Scanned Text", "btn_ocr")
                    
                    # Translation Logic
                    translated_text = "N/A"
                    if target_lang != "None":
                        try:
                            translated_text = GoogleTranslator(source='auto', target=lang_codes[target_lang]).translate(ocr_text)
                            st.markdown(f"### 🌍 Translation ({target_lang})")
                            st.success(translated_text)
                            render_copy_button(translated_text, f"Copy {target_lang} Translation", "btn_trans", color="#2e7d32")
                        except Exception as e:
                            st.error(f"Translation error: {e}")
                    
                    # Log History
                    st.session_state.ocr_history.insert(0, {
                        "Time": datetime.now().strftime("%H:%M:%S"),
                        "Original": ocr_text,
                        "Target": target_lang,
                        "Translation": translated_text
                    })
                else:
                    st.warning("No text detected. Try a different region.")

        if not select_all:
            st.image(cropped_img, caption="Crop Preview", use_container_width=True)

# --- History Section ---
if st.session_state.ocr_history:
    st.divider()
    st.subheader("📜 Recent Scan History")
    
    hist_df = pd.DataFrame(st.session_state.ocr_history)
    csv_data = hist_df.to_csv(index=False).encode('utf-8')
    st.download_button("📥 Download History (CSV)", data=csv_data, file_name="ocr_history.csv", mime="text/csv")
    
    for item in st.session_state.ocr_history[:10]:
        with st.expander(f"🕒 {item['Time']} | {item['Original'][:50]}..."):
            st.write(f"**Original:** {item['Original']}")
            if item['Target'] != "None":
                st.write(f"**{item['Target']} Translation:** {item['Translation']}")