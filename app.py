import streamlit as st
from google import genai
from PIL import Image

st.set_page_config(page_title="Gold Mini Pro Radar (MCX)", page_icon="🪙", layout="wide")

st.title("🪙 Gold Mini Pro Radar — रात के बाज़ार का विशेषज्ञ")
st.caption("Groww MCX Terminal (5-Min Chart + VWAP + Volume + Option Chain) की एक ही फोटो डालें और पक्का प्लान पाएं।")

# API Key प्राप्त करें
api_key = st.secrets.get("GEMINI_API_KEY", "") or st.secrets.get("GOOGLE_API_KEY", "")
if not api_key:
    api_key = st.sidebar.text_input("🔑 अपनी Google Gemini API Key डालें:", type="password")

if "gold_verdict" not in st.session_state:
    st.session_state.gold_verdict = ""

col1, col2 = st.columns([1.2, 1])

with col1:
    uploaded_img = st.file_uploader("📸 Groww Gold Mini Terminal का पूरा स्क्रीनशॉट अपलोड करें", type=["png", "jpg", "jpeg"])
    if uploaded_img is not None:
        img = Image.open(uploaded_img)
        st.image(img, caption="Gold Mini (Chart + VWAP + Volume + Option Chain)", use_container_width=True)

with col2:
    st.subheader("🎯 ट्रेड विश्लेषण और पक्का प्लान")
    if uploaded_img is not None:
        if st.button("🚀 Gold Mini का सटीक फैसला निकालें", type="primary", use_container_width=True):
            if not api_key:
                st.error("⚠️ कृपया API Key डालें।")
            else:
                with st.spinner("AI चार्ट, VWAP, Volume और Option Chain के Greeks का मिलान कर रहा है..."):
                    try:
                        client = genai.Client(api_key=api_key)
                        gold_prompt = (
                            "आप MCX Gold Mini (GOLDM) के एक अनुभवी और अनुशासित इंट्राडे विश्लेषक हैं। "
                            "इस स्क्रीनशॉट में बाईं तरफ 5-मिनट चार्ट (VWAP की हल्की नीली रेखा, नीचे Volume पट्टियाँ, Regression Trend चैनल और सपोर्ट/रेजिस्टेंस लाइन्स) "
                            "और दाईं तरफ Option Chain (Theta, Delta, IV, Call OI, Call LTP, Strike, Put LTP, Put OI) दी गई है।\n\n"
                            "इन सभी का गहराई से मिलान करके सरल हिंदी में केवल इन 5 बिंदुओं में सटीक जवाब दें:\n"
                            "1. 🚦 **अंतिम फैसला (BUY CALL / BUY PUT / या 🛑 अभी रुकें):** यदि कीमत चैनल के बीच में फंसी है या Volume कमज़ोर है, तो साफ 'अभी रुकें' बोलें। केवल तभी ट्रेड दें जब कम से कम 150–250 पॉइंट की साफ चाल (Breakout/Bounce) बन रही हो।\n"
                            "2. 📊 **चार्ट + VWAP + Volume की गवाही:** कीमत VWAP के ऊपर है या नीचे, Regression चैनल किस तरफ झुक रहा है, और Volume क्या संकेत दे रहा है?\n"
                            "3. ⛓️ **Option Chain (OI) की असली चाल:** किस स्ट्राइक पर Call Writers या Put Writers डर कर भाग रहे हैं (Negative %) और कहाँ मज़बूत दीवार है?\n"
                            "4. 🎯 **सही ATM स्ट्राइक और Greeks (1 लॉट = 100g):** यदि ट्रेड बन रहा है, तो सबसे सही ATM स्ट्राइक (जैसे 1,25,500 CE या PE), उसका मौजूदा भाव (LTP), Delta (रफ़्तार) और Theta (Time Decay) लिखें।\n"
                            "5. 🛡️ **सटीक लेवल्स (Gold Mini Futures के भाव में):**\n"
                            "   - **Entry भाव:** ...\n"
                            "   - **Safe Exit (लक्ष्य से 20 पॉइंट पहले):** ...\n"
                            "   - **सख्त Stop-Loss:** ..."
                        )
                        response = client.models.generate_content(
                            model="gemini-3.5-flash-lite",
                            contents=[gold_prompt, img]
                        )
                        st.session_state.gold_verdict = response.text
                    except Exception as e:
                        st.error(f"त्रुटि आई: {e}")

        if st.session_state.gold_verdict:
            st.markdown(st.session_state.gold_verdict)
    else:
        st.info("👈 बाईं तरफ Groww के Gold Mini Terminal की फोटो अपलोड करें—फैसला यहाँ दिखेगा।")
        st.markdown("""
        **रात के लिए 3 सुनहरे नियम:**
        * ⏰ **सही समय:** शाम **6:30 PM से रात 10:00 PM** (अमेरिकी बाज़ार सत्र)।
        * ⚠️ **खबर अलर्ट:** रात **7:00 PM और 8:30 PM** के ठीक पहले नए सौदे से बचें।
        * 1️⃣ **1-Lot नियम:** पूरे हफ्ते केवल **1 लॉट** में ही अभ्यास करें।
        """)
