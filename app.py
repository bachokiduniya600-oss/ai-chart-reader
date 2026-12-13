import streamlit as st
from google import genai
from PIL import Image

st.set_page_config(page_title="AI Chart Analyzer (5m + 15m)", layout="centered")

st.title("📈 AI Multi-Timeframe Chart Reader")
st.caption("5-मिनट और 15-मिनट का चार्ट अपलोड करें — तुरंत ट्रेडिंग आइडिया पाएं")

with st.sidebar:
    st.header("🔑 AI Settings")
    api_key = st.text_input("Google Gemini API Key डालें", type="password")
    st.caption("मुफ्त Key के लिए aistudio.google.com पर जाएं")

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
            with st.spinner("AI दोनों चार्ट्स को पढ़ रहा है..."):
                try:
                    client = genai.Client(api_key=api_key)
                    prompt_text = (
                        "आप एक अनुभवी भारतीय स्टॉक मार्केट टेक्निकल एनालिस्ट हैं। "
                        "पहली इमेज 15-मिनट का चार्ट है और दूसरी इमेज 5-मिनट का चार्ट है। "
                        "दोनों चार्ट्स को मिलाकर सरल हिंदी में बताएं:\n"
                        "1. मुख्य ट्रेंड (15m के हिसाब से तेज़ी, मंदी या साइडवेज)\n"
                        "2. सटीक Support और Resistance लेवल्स (प्राइस नंबर लिखें)\n"
                        "3. Fake Breakout या ट्रैप का खतरा (कैंडल की Wicks देखकर बताएं)\n"
                        "4. पेपर ट्रेडिंग आइडिया: संभावित Entry ज़ोन, Safe Target (रुकावट से 10 पॉइंट पहले), और Stop-Loss।\n"
                        "अंत में यह भी लिखें कि यह केवल शैक्षणिक विश्लेषण है।"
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
