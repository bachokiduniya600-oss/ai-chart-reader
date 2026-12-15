import streamlit as st
import pandas as pd
import json
import io
from datetime import datetime
from google import genai
from PIL import Image, ImageDraw

st.set_page_config(page_title="Gold Mini Pro Radar (MCX)", page_icon="🪙", layout="wide")

st.title("🪙 Gold Mini Pro Radar — स्मार्ट मेमोरी और ऑटो-स्कोरकार्ड")
st.caption("Groww MCX Terminal की फोटो डालें—AI सिग्नल भी देगा, वर्चुअल ट्रेड भी दर्ज करेगा और अगली फोटो में खुद Target/SL का हिसाब भी रखेगा।")

api_key = st.secrets.get("GEMINI_API_KEY", "") or st.secrets.get("GOOGLE_API_KEY", "")
if not api_key:
    api_key = st.sidebar.text_input("🔑 अपनी Google Gemini API Key डालें:", type="password")

# स्थायी मेमोरी (Session State)
if "gold_verdict" not in st.session_state:
    st.session_state.gold_verdict = ""
if "active_trade" not in st.session_state:
    st.session_state.active_trade = None
if "trade_history" not in st.session_state:
    st.session_state.trade_history = []

col1, col2 = st.columns([1.2, 1])

with col1:
    uploaded_img = st.file_uploader("📸 Groww Gold Mini Terminal का स्क्रीनशॉट अपलोड करें", type=["png", "jpg", "jpeg"])
    if uploaded_img is not None:
        img = Image.open(uploaded_img)
        st.image(img, caption="Gold Mini Live Terminal", use_container_width=True)

with col2:
    st.subheader("🎯 लाइव विश्लेषण और ऑटो-ट्रेड ट्रैकर")

    # यदि कोई वर्चुअल ट्रेड पहले से चल रहा है तो दिखाएं
    if st.session_state.active_trade:
        t = st.session_state.active_trade
        st.warning(f"⏳ **चल रहा वर्चुअल ट्रेड:** {t['signal']} ({t['strike']}) | **Entry:** {t['entry']} | **Target:** {t['target']} | **SL:** {t['sl']}")

    if uploaded_img is not None:
        if st.button("🚀 Gold Mini का सटीक फैसला और हिसाब निकालें", type="primary", use_container_width=True):
            if not api_key:
                st.error("⚠️ कृपया API Key डालें।")
            else:
                with st.spinner("AI चार्ट, VWAP, Volume, Option Chain और पुराने ट्रेड की जांच कर रहा है..."):
                    try:
                        client = genai.Client(api_key=api_key)
                        active_info = json.dumps(st.session_state.active_trade, ensure_ascii=False) if st.session_state.active_trade else "कोई पुराना ट्रेड सक्रिय नहीं है।"

                        gold_prompt = (
                            "आप MCX Gold Mini (GOLDM) के अनुभवी विश्लेषक हैं। इस स्क्रीनशॉट में बाईं तरफ 5-Min चार्ट (VWAP, Volume, Regression Channel) और दाईं तरफ Option Chain है।\n"
                            f"वर्तमान सक्रिय वर्चुअल ट्रेड: {active_info}\n\n"
                            "केवल वैध JSON फॉर्मेट में जवाब दें (कोई अतिरिक्त टेक्स्ट या markdown नहीं):\n"
                            "{\n"
                            '  "prev_trade_status": "NONE (यदि कोई सक्रिय ट्रेड नहीं था), ACTIVE (यदि अभी भी Target और SL के बीच है), TARGET_HIT (यदि नई फोटो में कीमत Target तक पहुँच गई), या SL_HIT (यदि Stop-Loss कट गया)",\n'
                            '  "prev_trade_note": "पिछले ट्रेड का संक्षिप्त हाल हिंदी में",\n'
                            '  "signal": "BUY CALL, BUY PUT, या WAIT (यदि चाल साफ नहीं या 150 पॉइंट से कम जगह है)",\n'
                            '  "strike": "जैसे 1,25,500 CE या 1,26,000 PE (यदि WAIT है तो - लिखें)",\n'
                            '  "entry_price": 125700,\n'
                            '  "target_price": 125900,\n'
                            '  "sl_price": 125580,\n'
                            '  "analysis_hindi": "5 छोटे बिंदुओं में हिंदी विश्लेषण: 1. अंतिम फैसला, 2. चार्ट+VWAP+Volume की गवाही, 3. Option Chain OI की चाल, 4. ATM स्ट्राइक व Delta/Theta, 5. सटीक Entry, Safe Exit और SL"\n'
                            "}"
                        )
                        response = client.models.generate_content(
                            model="gemini-3.5-flash-lite",
                            contents=[gold_prompt, img]
                        )
                        raw = response.text.strip().replace("```json", "").replace("```", "").strip()
                        res_data = json.loads(raw)

                        # 1. पहले पुराने चल रहे ट्रेड का हिसाब निपटाएं
                        if st.session_state.active_trade:
                            status = res_data.get("prev_trade_status", "ACTIVE")
                            if status in ["TARGET_HIT", "SL_HIT"]:
                                closed_t = st.session_state.active_trade.copy()
                                closed_t["परिणाम"] = "✅ TARGET HIT (जीत)" if status == "TARGET_HIT" else "❌ SL HIT (हार)"
                                closed_t["बंद समय"] = datetime.now().strftime("%I:%M %p")
                                st.session_state.trade_history.append(closed_t)
                                st.session_state.active_trade = None

                        # 2. यदि कोई ट्रेड सक्रिय नहीं है और नया BUY सिग्नल मिला है, तो ऑटो-एंट्री लें
                        if st.session_state.active_trade is None and res_data["signal"] in ["BUY CALL", "BUY PUT"]:
                            st.session_state.active_trade = {
                                "समय": datetime.now().strftime("%I:%M %p"),
                                "signal": res_data["signal"],
                                "strike": res_data["strike"],
                                "entry": res_data["entry_price"],
                                "target": res_data["target_price"],
                                "sl": res_data["sl_price"]
                            }

                        st.session_state.gold_verdict = res_data["analysis_hindi"]
                        st.rerun()
                    except Exception as e:
                        st.error(f"त्रुटि आई: {e}")

        if st.session_state.gold_verdict:
            st.markdown(st.session_state.gold_verdict)
    else:
        st.info("👈 बाईं तरफ Groww के Gold Mini Terminal की फोटो अपलोड करें—AI खुद सिग्नल और वर्चुअल ट्रेड का हिसाब रखेगा।")

# नीचे पक्का स्कोरकार्ड और JPEG फोटो में रिकॉर्ड सेव करने की सुविधा
st.divider()
st.subheader("📊 आपका वर्चुअल पेपर-ट्रेडिंग स्कोरकार्ड (Live History)")

if st.button("🗑️ पुराना हिसाब साफ करें"):
    st.session_state.active_trade = None
    st.session_state.trade_history = []
    st.session_state.gold_verdict = ""
    st.rerun()

if st.session_state.trade_history:
    hist_df = pd.DataFrame(st.session_state.trade_history)
    wins = len(hist_df[hist_df["परिणाम"].str.contains("TARGET")])
    total = len(hist_df)
    st.success(f"🏆 **कुल पूरे हुए टेस्ट:** {total} | **जीत (Target Hit):** {wins} | **सटीकता:** {round((wins/total)*100, 1)}%")
    st.dataframe(hist_df, use_container_width=True)

    # स्कोरकार्ड की साफ JPEG फोटो बनाएं
    card_h = 160 + (len(st.session_state.trade_history) * 45)
    card_img = Image.new("RGB", (920, card_h), color=(255, 255, 255))
    draw = ImageDraw.Draw(card_img)

    draw.rectangle([0, 0, 920, 65], fill=(25, 45, 85))
    draw.text((25, 22), f"GOLD MINI PRO RADAR - SCORECARD  |  Total: {total}  |  Wins: {wins}  |  Accuracy: {round((wins/total)*100, 1)}%", fill=(255, 255, 255))
    draw.text((25, 85), "Time        Signal       Strike          Entry        Target       SL           Result", fill=(50, 50, 50))
    draw.line([(20, 110), (900, 110)], fill=(180, 180, 180), width=2)

    y_pos = 125
    for row in st.session_state.trade_history:
        res_clean = "TARGET HIT (WIN)" if "TARGET" in row["परिणाम"] else "SL HIT (LOSS)"
        row_color = (0, 130, 60) if "WIN" in res_clean else (200, 0, 0)
        line_txt = f"{row['समय']:<11} {row['signal']:<12} {str(row['strike']):<15} {str(row['entry']):<12} {str(row['target']):<12} {str(row['sl']):<12} {res_clean}"
        draw.text((25, y_pos), line_txt, fill=row_color)
        y_pos += 42

    buf = io.BytesIO()
    card_img.save(buf, format="JPEG", quality=95)
    st.download_button("📸 पूरा हिसाब JPEG फोटो में डाउनलोड करें", data=buf.getvalue(), file_name="Gold_Mini_Scorecard.jpg", mime="image/jpeg")
else:
    st.caption("अभी तक कोई वर्चुअल ट्रेड पूरा नहीं हुआ है। जैसे ही AI कोई BUY सिग्नल देगा, वह यहाँ अपने आप दर्ज होकर अगली फोटो पर अपना परिणाम दिखाएगा।")
