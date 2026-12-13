import pandas as pd
import streamlit as st
from google import genai
from PIL import Image

st.set_page_config(page_title="Liquidity & Pullback Map Reader", layout="centered")

st.title("🗺️ Chart Liquidity & Pullback Map")
st.caption("जूम किए हुए 15m और 5m चार्ट डालें + (वैकल्पिक) डेटा जोड़कर डबल कन्फर्मेशन पाएं")

with st.sidebar:
    st.header("🔑 AI Settings")
    api_key = st.text_input("Google Gemini API Key डालें", type="password")
    st.caption("मुफ्त Key के लिए https://google.com पर जाएं")
    st.divider()
    st.info("💡 **बेस्ट रिजल्ट टिप:** चार्ट को थोड़ा **ज़ूम (Zoom-in)** करके अपलोड करें (पिछले 1-2 दिन की कैंडल्स)।")

col1, col2 = st.columns(2)
with col1:
    img_15m = st.file_uploader("1️⃣ 15-मिनट चार्ट (बड़े लेवल्स के लिए)", type=["png", "jpg", "jpeg"])
with col2:
    img_5m = st.file_uploader("2️⃣ 5-मिनट चार्ट (करीबी चाल के लिए)", type=["png", "jpg", "jpeg"])

# --- नया फीचर: वैकल्पिक (Optional) अतिरिक्त डेटा बॉक्स ---
with st.expander("➕ ज्यादा भरोसे के लिए अतिरिक्त डेटा जोड़ें (Optional)"):
    extra_notes = st.text_input(
        "कल का हाई/लो या कोई खास लेवल लिखें (जैसे: PDH 218, PDL 209)",
        placeholder="यहाँ लिखें (खाली भी छोड़ सकते हैं)..."
    )
    opt_csv = st.file_uploader("या Nifty/BankNifty की Option Chain CSV फाइल डालें (Optional)", type=["csv"])

if img_15m and img_5m:
    image_15 = Image.open(img_15m)
    image_5 = Image.open(img_5m)

    c1, c2 = st.columns(2)
    with c1:
        st.image(image_15, caption="15-Min Zoomed Chart", use_container_width=True)
    with c2:
        st.image(image_5, caption="5-Min Zoomed Chart", use_container_width=True)

    if st.button("🗺️ चार्ट और डेटा का मैप निकालें", type="primary"):
        if not api_key:
            st.error("⚠️ कृपया बाईं तरफ (Sidebar `>`) अपनी Google API Key डालें।")
        else:
            with st.spinner("AI चार्ट और अतिरिक्त डेटा को मिलाकर विश्लेषण कर रहा है..."):
                try:
                    # अगर CSV अपलोड की गई है, तो उसका मुख्य डेटा पढ़ें
                    csv_summary = ""
                    if opt_csv is not None:
                        raw_df = pd.read_csv(opt_csv, skiprows=2, header=None)
                        csv_summary = f"\nअतिरिक्त NSE Option Chain डेटा (टॉप पंक्तियाँ):\n{raw_df.dropna(how='all').head(25).to_string()}"

                    notes_summary = f"\nयूजर द्वारा दिए गए मुख्य लेवल्स: {extra_notes}" if extra_notes else ""

                    client = genai.Client(api_key=api_key)
                    prompt_text = (
                        "आप एक प्राइस-एक्शन और लिक्विडिटी (Smart Money Concepts) विशेषज्ञ हैं। "
                        "पहली इमेज 15-मिनट का ज़ूम किया हुआ चार्ट है और दूसरी इमेज 5-मिनट का ज़ूम किया हुआ चार्ट है। "
                        f"{notes_summary}{csv_summary}\n\n"
                        "चार्ट और दिए गए अतिरिक्त डेटा (यदि उपलब्ध हो) को मिलाकर एक साफ मैप सरल हिंदी में समझाएं:\n\n"
                        "### 1. असली Support और Resistance एरिया\n"
                        "- **ऊपर का Resistance ज़ोन:** [सटीक प्राइस रेंज]\n"
                        "- **नीचे का Support ज़ोन:** [सटीक प्राइस रेंज]\n\n"
                        "### 2. भीड़ के Stop-Loss (Liquidity) कहाँ छिपे हैं?\n"
                        "- **ऊपर का SL ज़ोन (Buy Side Liquidity):** स्विंग हाई / ऊपरी बत्तियों के ऊपर या OI के हिसाब से कहाँ स्टॉप-लॉस लगे हैं?\n"
                        "- **नीचे का SL ज़ोन (Sell Side Liquidity):** स्विंग लो / निचली बत्तियों के नीचे या OI के हिसाब से कहाँ स्टॉप-लॉस लगे हैं?\n\n"
                        "### 3. बाज़ार कहाँ से Pullback ले सकता है या नीचे जा सकता है?\n"
                        "- **तेज़ी का रास्ता (Pullback / Bounce):** किस सटीक लेवल से टकराकर वापस ऊपर मुड़ सकता है और कहाँ तक जा सकता है?\n"
                        "- **मंदी का रास्ता (Rejection / Breakdown):** किस सटीक लेवल से टकराकर वापस नीचे गिर सकता है और कहाँ तक आ सकता है?\n\n"
                        "*(नोट: यह विश्लेषण केवल शैक्षणिक और पेपर ट्रेडिंग अभ्यास के लिए है।)*"
                    )
                    input_list = list((prompt_text, image_15, image_5))
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=input_list
                    )
                    st.divider()
                    st.subheader("🧭 लिक्विडिटी और पुलबैक मैप रिपोर्ट")
                    st.markdown(response.text)
                except Exception as e:
                    st.error(f"एरर आया: {e}")
else:
    st.info("👆 ऊपर दोनों बॉक्स में ज़ूम किए हुए 15-मिनट और 5-मिनट के चार्ट अपलोड करें।")
