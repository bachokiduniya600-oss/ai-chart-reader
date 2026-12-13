import streamlit as st
from google import genai
from PIL import Image

st.set_page_config(page_title="AI Chart Analyzer (5m + 15m)", layout="centered")

st.title("📈 AI Multi-Timeframe Chart Reader")
st.caption("5-मिनट और 15-मिनट का चार्ट अपलोड करें — सटीक दिशा और लेवल पाएं")

with st.sidebar:
    st.header("🔑 AI Settings")
    api_key = st.text_input("Google Gemini API Key डालें", type="password")
    st.caption("मुफ्त Key के लिए https://google.com पर जाएं")

col1, col2 = st.columns(2)
with col1:
    img_15m = st.file_uploader("1️⃣ 15-मिनट चार्ट (Trend के लिए)", type=["png", "jpg", "jpeg"])
with col2:
    img_5m = st.file_uploader("2️⃣ 5-मिनट चार्ट (Entry के लिए)", type=["png", "jpg", "jpeg"])

if img_15m and img_5m:
    image_15 = Image.open(img_15m)
    image_5 = Image.open(img_5m)

    c1, c2 = st.columns(2)
    with c1:
        st.image(image_15, caption="15-Min Chart", use_container_width=True)
    with c2:
        st.image(image_5, caption="5-Min Chart", use_container_width=True)

    if st.button("🔍 चार्ट का विश्लेषण करें (Analyze Charts)", type="primary"):
        if not api_key:
            st.error("⚠️ कृपया बाईं तरफ (Sidebar `>`) अपनी Google API Key डालें।")
        else:
            with st.spinner("AI दोनों चार्ट्स की गहराई से जांच कर रहा है..."):
                try:
                    client = genai.Client(api_key=api_key)
                    prompt_text = (
                        "आप एक अनुभवी भारतीय स्टॉक मार्केट टेक्निकल एनालिस्ट हैं। "
                        "पहली इमेज 15-मिनट का चार्ट है और दूसरी इमेज 5-मिनट का चार्ट है। "
                        "दोनों चार्ट्स को मिलाकर सरल और स्पष्ट हिंदी में नीचे दिए गए फॉर्मेट में रिपोर्ट दें:\n\n"
                        "### 1. Support और Resistance लेवल्स\n"
                        "- **करीबी Resistance (50-100 पॉइंट रेंज):** [सटीक प्राइस नंबर]\n"
                        "- **बड़ा Resistance (Major):** [सटीक प्राइस नंबर]\n"
                        "- **करीबी Support (50-100 पॉइंट रेंज):** [सटीक प्राइस नंबर]\n"
                        "- **बड़ा Support (Major):** [सटीक प्राइस नंबर]\n\n"
                        "### 2. Fake Breakout / ट्रैप जांच\n"
                        "- कैंडल की Wicks और चाल देखकर बताएं कि क्या ऊपर या नीचे कोई जाल (Trap) बन रहा है।\n\n"
                        "### 3. पेपर ट्रेडिंग प्लान\n"
                        "- **संभावित Entry ज़ोन:** [प्राइस रेंज]\n"
                        "- **Safe Target (रुकावट से 10 पॉइंट पहले):** [सटीक प्राइस नंबर]\n"
                        "- **Stop-Loss:** [सटीक प्राइस नंबर]\n\n"
                        "---\n"
                        "### 🎯 अंतिम फैसला (FINAL VERDICT)\n"
                        "रिपोर्ट के अंत में बिल्कुल साफ और बोल्ड अक्षरों में इन 4 श्रेणियों में से सही स्थिति चुनकर लिखें:\n"
                        "- **बाज़ार की स्थिति:** [इनमें से एक चुनें: 🚀 STRONG BUY (तेज़ उछाल) / 🐢 SLOW MARKET (धीमी या साइडवेज चाल) / 🔻 STRONG SELL (तेज़ गिरावट) / 📉 SLOW DOWNTREND (बाज़ार धीरे-धीरे नीचे जाएगी)]\n"
                        "- **निर्णायक लेवल:** किस सटीक प्राइस लेवल के ऊपर निकलने पर Strong Buy बनेगा, या किस लेवल के नीचे जाने पर Strong Sell बनेगा।\n"
                        "- **अधिकतम लक्ष्य (Potential Reach):** बाज़ार उस दिशा में किस सटीक लेवल तक जा सकता है।\n\n"
                        "*(नोट: अंत में एक लाइन में लिखें कि यह केवल शैक्षणिक और पेपर ट्रेडिंग अभ्यास के लिए है।)*"
                    )
                    input_list = list((prompt_text, image_15, image_5))
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=input_list
                    )
                    st.divider()
                    st.subheader("🧭 AI चार्ट विश्लेषण रिपोर्ट")
                    st.markdown(response.text)
                except Exception as e:
                    st.error(f"एरर आया: {e}")
else:
    st.info("👆 ऊपर दोनों बॉक्स में 15-मिनट और 5-मिनट के चार्ट की फोटो अपलोड करें।")
