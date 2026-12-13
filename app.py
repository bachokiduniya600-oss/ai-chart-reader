import streamlit as st
from google import genai
from PIL import Image

st.set_page_config(page_title="Pro AI Chart Analyzer (5m + 15m)", layout="centered")

st.title("📈 Pro AI Multi-Timeframe Chart Reader")
st.caption("Volume + VWAP आधारित सटीक विश्लेषण और Strict No-Trade फ़िल्टर")

with st.sidebar:
    st.header("🔑 AI Settings")
    api_key = st.text_input("Google Gemini API Key डालें", type="password")
    st.caption("मुफ्त Key के लिए https://google.com पर जाएं")
    st.divider()
    st.info("💡 **बेस्ट रिजल्ट टिप:** स्क्रीनशॉट लेने से पहले चार्ट पर **Volume** और **VWAP (या 20 EMA)** इंडिकेटर जरूर लगा लें।")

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

    if st.button("🔍 चार्ट की सख्त जांच करें (Analyze Charts)", type="primary"):
        if not api_key:
            st.error("⚠️ कृपया बाईं तरफ (Sidebar `>`) अपनी Google API Key डालें।")
        else:
            with st.spinner("AI Volume, VWAP और प्राइस एक्शन की जांच कर रहा है..."):
                try:
                    client = genai.Client(api_key=api_key)
                    prompt_text = (
                        "आप एक बेहद अनुशासित और सख्त भारतीय स्टॉक मार्केट टेक्निकल एनालिस्ट हैं। "
                        "पहली इमेज 15-मिनट का चार्ट है और दूसरी इमेज 5-मिनट का चार्ट है।\n\n"
                        "### विश्लेषण के सख्त नियम:\n"
                        "1. **Multi-Timeframe Alignment:** 15-मिनट और 5-मिनट दोनों चार्ट एक ही दिशा में होने चाहिए। यदि दोनों अलग दिशा दिखा रहे हैं, तो ट्रेड न दें।\n"
                        "2. **Volume और VWAP/EMA की पुष्टि:** चार्ट पर नीचे Volume की पट्टियाँ और VWAP/EMA लाइन देखें। यदि ब्रेकआउट पर Volume कम है या कैंडल में लंबी बत्ती (Wick) है, तो उसे Fake मानें।\n"
                        "3. **No-Trade नियम:** यदि बाज़ार एक छोटी रेंज में फंसा है (Sideways) या स्पष्ट सबूत नहीं है, तो जबरदस्ती Buy या Sell न बताएं—साफ 'NO TRADE' लिखें।\n\n"
                        "### रिपोर्ट का फॉर्मेट (सरल हिंदी में):\n"
                        "#### 1. वॉल्यूम और ट्रेंड की सच्चाई\n"
                        "- 15m और 5m चार्ट क्या एक ही दिशा में हैं? Volume और VWAP/EMA क्या संकेत दे रहे हैं?\n\n"
                        "#### 2. सटीक लेवल्स और ट्रैप जांच\n"
                        "- **करीबी Resistance (50-100 पॉइंट):** [प्राइस नंबर]\n"
                        "- **करीबी Support (50-100 पॉइंट):** [प्राइस नंबर]\n"
                        "- **Fake Breakout खतरा:** [हाँ/नहीं और कारण]\n\n"
                        "#### 3. पेपर ट्रेडिंग प्लान (केवल तभी जब सेटअप मजबूत हो)\n"
                        "- **Entry ज़ोन:** [प्राइस रेंज या 'अभी एंट्री न लें']\n"
                        "- **Safe Target (रुकावट से 10-15 पॉइंट पहले):** [सटीक प्राइस नंबर]\n"
                        "- **Stop-Loss:** [सटीक प्राइस नंबर]\n\n"
                        "---\n"
                        "### 🎯 अंतिम फैसला (FINAL VERDICT)\n"
                        "- **बाज़ार की स्थिति:** [इनमें से सटीक एक चुनें: 🚀 STRONG BUY / 🔻 STRONG SELL / 🐢 SLOW MARKET (धीमी चाल) / 🚫 NO TRADE (अभी इंतज़ार करें)]\n"
                        "- **निर्णायक लेवल:** किस लेवल के ऊपर Strong Buy बनेगा या किस लेवल के नीचे Strong Sell बनेगा।\n"
                        "- **अधिकतम लक्ष्य:** बाज़ार उस दिशा में किस सटीक लेवल तक जा सकता है।\n\n"
                        "*(नोट: यह केवल शैक्षणिक और पेपर ट्रेडिंग अभ्यास के लिए है।)*"
                    )
                    input_list = list((prompt_text, image_15, image_5))
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=input_list
                    )
                    st.divider()
                    st.subheader("🧭 Pro AI चार्ट विश्लेषण रिपोर्ट")
                    st.markdown(response.text)
                except Exception as e:
                    st.error(f"एरर आया: {e}")
else:
    st.info("👆 ऊपर दोनों बॉक्स में 15-मिनट और 5-मिनट के चार्ट की फोटो अपलोड करें (Volume और VWAP के साथ)।")
