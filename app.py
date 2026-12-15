import streamlit as st
import pandas as pd
import json
import io
from datetime import datetime
from google import genai
from PIL import Image, ImageDraw

st.set_page_config(page_title="Gold Mini Pro Radar (MCX)", page_icon="🪙", layout="wide")

st.title("🪙 Gold Mini Pro Radar — 2-फोटो तुलना और ₹ हिसाब-किताब")
st.caption("पिछली फोटो से Option Chain व चार्ट की तुलना + 1 लॉट (100g) में लगी पूंजी, बिक्री और शुद्ध ₹ मुनाफा/नुकसान ट्रैकर।")

api_key = st.secrets.get("GEMINI_API_KEY", "") or st.secrets.get("GOOGLE_API_KEY", "")
if not api_key:
    api_key = st.sidebar.text_input("🔑 अपनी Google Gemini API Key डालें:", type="password")

# स्थायी मेमोरी (Session State)
if "gold_verdict" not in st.session_state:
    st.session_state.gold_verdict = ""
if "prev_img" not in st.session_state:
    st.session_state.prev_img = None
if "prev_time" not in st.session_state:
    st.session_state.prev_time = ""
if "active_trade" not in st.session_state:
    st.session_state.active_trade = None
if "trade_history" not in st.session_state:
    st.session_state.trade_history = []

col1, col2 = st.columns([1.2, 1])

with col1:
    uploaded_img = st.file_uploader("📸 Groww Gold Mini Terminal की ताज़ा स्क्रीनशॉट अपलोड करें", type=["png", "jpg", "jpeg"])
    if uploaded_img is not None:
        curr_img = Image.open(uploaded_img)
        st.image(curr_img, caption=f"ताज़ा फोटो (पिछली फोटो मेमोरी: {st.session_state.prev_time if st.session_state.prev_time else 'अभी कोई नहीं'})", use_container_width=True)

with col2:
    st.subheader("🎯 2-फोटो तुलना और 1-लॉट ₹ ट्रैकर")

    if st.session_state.prev_img is not None:
        st.info(f"🔄 **तुलना मोड चालू:** AI आपकी पिछली फोटो (**{st.session_state.prev_time}**) और इस नई फोटो का मिलान करेगा।")
    else:
        st.caption("ℹ️ यह पहली फोटो है—इसके बाद जब आप अगली फोटो डालेंगे, तो AI दोनों का तुलनात्मक बदलाव भी बताएगा।")

    # यदि कोई वर्चुअल ट्रेड पहले से चल रहा है तो दिखाएं
    if st.session_state.active_trade:
        t = st.session_state.active_trade
        st.warning(
            f"⏳ **चल रहा ट्रेड (1 Lot = 100g):** {t['signal']} (**{t['strike']}**) | "
            f"**Futures Entry:** {t['fut_entry']} (Target: {t['fut_target']} / SL: {t['fut_sl']}) | "
            f"**Option खरीद:** ₹{t['opt_buy']} (**लगी पूंजी: ₹{t['capital']:,}**)"
        )

    if uploaded_img is not None:
        if st.button("🚀 पिछली फोटो से तुलना करें और पक्का फैसला निकालें", type="primary", use_container_width=True):
            if not api_key:
                st.error("⚠️ कृपया API Key डालें।")
            else:
                with st.spinner("AI पिछली फोटो और नई फोटो के चार्ट, Volume, Option Chain और रुपये का हिसाब जोड़ रहा है..."):
                    try:
                        client = genai.Client(api_key=api_key)
                        active_info = json.dumps(st.session_state.active_trade, ensure_ascii=False) if st.session_state.active_trade else "कोई पुराना ट्रेड सक्रिय नहीं है।"
                        has_prev = "हाँ, पहली फोटो पुरानी है और दूसरी फोटो ताज़ा है—दोनों की तुलना ज़रूर करें।" if st.session_state.prev_img is not None else "यह पहली फोटो है, पिछली फोटो उपलब्ध नहीं है।"

                        gold_prompt = (
                            "आप MCX Gold Mini (GOLDM) के अनुभवी विश्लेषक हैं। स्क्रीनशॉट में बाईं तरफ 5-Min चार्ट (VWAP, Volume, Regression Channel) और दाईं तरफ Option Chain (Theta, Delta, IV, Call OI, Call LTP, Strike, Put LTP, Put OI) है।\n"
                            f"तुलना स्थिति: {has_prev}\n"
                            f"वर्तमान सक्रिय वर्चुअल ट्रेड (1 Lot = 100g, Multiplier = 10): {active_info}\n\n"
                            "नियम:\n"
                            "- Gold Mini में 1 Lot = 100g (यानी Option LTP को 10 से गुणा करने पर कुल रुपये निकलते हैं)।\n"
                            "- यदि पिछली फोटो दी गई है, तो दोनों फोटो में Futures भाव, Volume और Option Chain के Call/Put OI बदलाव की सीधी तुलना करें।\n"
                            "- यदि चाल साफ नहीं है या 150 पॉइंट से कम रास्ता है, तो signal में 'WAIT' दें।\n\n"
                            "केवल वैध JSON फॉर्मेट में जवाब दें (कोई अतिरिक्त टेक्स्ट या markdown नहीं):\n"
                            "{\n"
                            '  "prev_trade_status": "NONE (यदि कोई ट्रेड सक्रिय नहीं था), ACTIVE (यदि अभी भी चल रहा है), TARGET_HIT (यदि ताज़ा फोटो में Futures कीमत Target तक पहुँच गई), या SL_HIT (यदि Stop-Loss कट गया)",\n'
                            '  "curr_option_ltp": 2650.0,\n'
                            '  "signal": "BUY CALL, BUY PUT, या WAIT",\n'
                            '  "strike": "जैसे 1,25,500 CE या 1,26,000 PE (यदि WAIT है तो - लिखें)",\n'
                            '  "fut_entry": 125700,\n'
                            '  "fut_target": 125900,\n'
                            '  "fut_sl": 125580,\n'
                            '  "opt_buy_price": 2620.0,\n'
                            '  "opt_target_price": 2720.0,\n'
                            '  "opt_sl_price": 2560.0,\n'
                            '  "analysis_hindi": "6 स्पष्ट बिंदुओं में हिंदी विश्लेषण:\\n1. 🚦 **अंतिम फैसला:** ...\\n2. 🔄 **पिछली फोटो से तुलना (Data & Chart Change):** ...\\n3. 📊 **चार्ट + VWAP + Volume की गवाही:** ...\\n4. ⛓️ **Option Chain (OI) व Greeks (Delta/Theta):** ...\\n5. 🎯 **Futures व Option लेवल्स (Entry / Safe Exit / SL):** ...\\n6. 💰 **1 लॉट (100g) का ₹ हिसाब:** लगी पूंजी ₹..., संभावित मुनाफा ₹..., अधिकतम जोखिम ₹..."\n'
                            "}"
                        )

                        contents_list = [gold_prompt]
                        if st.session_state.prev_img is not None:
                            contents_list.append(st.session_state.prev_img)
                        contents_list.append(curr_img)

                        response = client.models.generate_content(
                            model="gemini-3.5-flash-lite",
                            contents=contents_list
                        )
                        raw = response.text.strip().replace("```json", "").replace("```", "").strip()
                        res_data = json.loads(raw)

                        # 1. पहले पुराने चल रहे ट्रेड का ₹ हिसाब निपटाएं
                        if st.session_state.active_trade:
                            status = res_data.get("prev_trade_status", "ACTIVE")
                            if status in ["TARGET_HIT", "SL_HIT"]:
                                closed_t = st.session_state.active_trade.copy()
                                sell_opt = float(res_data.get("curr_option_ltp", closed_t["opt_target"] if status == "TARGET_HIT" else closed_t["opt_sl"]))
                                buy_opt = float(closed_t["opt_buy"])
                                sell_val = round(sell_opt * 10, 2)
                                buy_val = round(buy_opt * 10, 2)
                                pnl_rs = round(sell_val - buy_val, 2)

                                closed_t["बिक्री भाव (Opt)"] = f"₹{sell_opt}"
                                closed_t["बिक्री मूल्य (₹)"] = f"₹{sell_val:,.0f}"
                                closed_t["शुद्ध लाभ/हानि (₹)"] = f"+₹{pnl_rs:,.0f}" if pnl_rs >= 0 else f"-₹{abs(pnl_rs):,.0f}"
                                closed_t["परिणाम"] = "✅ TARGET HIT" if status == "TARGET_HIT" else "❌ SL HIT"
                                closed_t["बंद समय"] = datetime.now().strftime("%I:%M %p")
                                st.session_state.trade_history.append(closed_t)
                                st.session_state.active_trade = None

                        # 2. यदि कोई ट्रेड सक्रिय नहीं है और नया BUY सिग्नल मिला है, तो 1-Lot (100g) ऑटो-एंट्री लें
                        if st.session_state.active_trade is None and res_data["signal"] in ["BUY CALL", "BUY PUT"]:
                            opt_b = float(res_data.get("opt_buy_price", 0))
                            cap_used = round(opt_b * 10, 2)
                            st.session_state.active_trade = {
                                "समय": datetime.now().strftime("%I:%M %p"),
                                "signal": res_data["signal"],
                                "strike": res_data["strike"],
                                "fut_entry": res_data["fut_entry"],
                                "fut_target": res_data["fut_target"],
                                "fut_sl": res_data["fut_sl"],
                                "opt_buy": opt_b,
                                "opt_target": float(res_data.get("opt_target_price", opt_b + 80)),
                                "opt_sl": float(res_data.get("opt_sl_price", opt_b - 50)),
                                "capital": cap_used,
                                "लगी पूंजी (₹)": f"₹{cap_used:,.0f}"
                            }

                        # 3. वर्तमान फोटो को अगली तुलना के लिए मेमोरी में सेव करें
                        st.session_state.prev_img = curr_img
                        st.session_state.prev_time = datetime.now().strftime("%I:%M %p")
                        st.session_state.gold_verdict = res_data["analysis_hindi"]
                        st.rerun()
                    except Exception as e:
                        st.error(f"त्रुटि आई: {e}")

        if st.session_state.gold_verdict:
            st.markdown(st.session_state.gold_verdict)
    else:
        st.info("👈 बाईं तरफ Groww के Gold Mini Terminal की फोटो अपलोड करें—AI पिछली फोटो से तुलना और ₹ हिसाब दोनों रखेगा।")

# नीचे पक्का स्कोरकार्ड और JPEG फोटो में रिकॉर्ड सेव करने की सुविधा
st.divider()
st.subheader("📊 1-लॉट (100g) वर्चुअल पेपर-ट्रेडिंग स्कोरकार्ड और ₹ हिसाब")

if st.button("🗑️ पुराना हिसाब और फोटो मेमोरी साफ करें"):
    st.session_state.active_trade = None
    st.session_state.trade_history = []
    st.session_state.gold_verdict = ""
    st.session_state.prev_img = None
    st.session_state.prev_time = ""
    st.rerun()

if st.session_state.trade_history:
if st.session_state.trade_history:
    display_cols = ["समय", "बंद समय", "signal", "strike", "लगी पूंजी (₹)", "बिक्री मूल्य (₹)", "शुद्ध लाभ/हानि (₹)", "परिणाम"]
    hist_df = pd.DataFrame(st.session_state.trade_history)[display_cols]

    wins = len(hist_df[hist_df["परिणाम"].str.contains("TARGET")])
    total = len(hist_df)

    # कुल शुद्ध लाभ/हानि की गणना
    net_pnl = 0.0
    for row in st.session_state.trade_history:
        val_str = row["शुद्ध लाभ/हानि (₹)"].replace("₹", "").replace(",", "").replace("+", "")
        net_pnl += float(val_str)

    pnl_badge = f"+₹{net_pnl:,.0f}" if net_pnl >= 0 else f"-₹{abs(net_pnl):,.0f}"
    st.success(f"🏆 **कुल ट्रेड:** {total} | **जीत:** {wins} | **सटीकता:** {round((wins/total)*100, 1)}% | **कुल शुद्ध ₹ हिसाब:** {pnl_badge}")
    st.dataframe(hist_df, use_container_width=True)

    # स्कोरकार्ड की साफ JPEG फोटो बनाएं (रुपये के हिसाब के साथ)
    card_h = 175 + (len(st.session_state.trade_history) * 45)
    card_img = Image.new("RGB", (1020, card_h), color=(255, 255, 255))
    draw = ImageDraw.Draw(card_img)

    draw.rectangle([0, 0, 1020, 70], fill=(20, 40, 80))
    draw.text((25, 24), f"GOLD MINI (100g) SCORECARD  |  Trades: {total}  |  Wins: {wins}  |  Accuracy: {round((wins/total)*100, 1)}%  |  Net P&L: {pnl_badge}", fill=(255, 255, 255))
    draw.text((25, 90), "Time       Signal      Strike          Capital Used     Sold Value       Net P&L (Rs)     Result", fill=(40, 40, 40))
    draw.line([(20, 115), (1000, 115)], fill=(180, 180, 180), width=2)

    y_pos = 132
    for row in st.session_state.trade_history:
        res_clean = "TARGET HIT" if "TARGET" in row["परिणाम"] else "SL HIT"
        row_color = (0, 130, 60) if "TARGET" in res_clean else (200, 0, 0)
        cap_s = row["लगी पूंजी (₹)"].replace("₹", "Rs.")
        sold_s = row["बिक्री मूल्य (₹)"].replace("₹", "Rs.")
        pnl_s = row["शुद्ध लाभ/हानि (₹)"].replace("₹", "Rs.")
        line_txt = f"{row['समय']:<10} {row['signal']:<11} {str(row['strike']):<15} {cap_s:<16} {sold_s:<16} {pnl_s:<16} {res_clean}"
        draw.text((25, y_pos), line_txt, fill=row_color)
        y_pos += 42

    buf = io.BytesIO()
    card_img.save(buf, format="JPEG", quality=95)
    st.download_button("📸 पूरा ₹ हिसाब JPEG फोटो में डाउनलोड करें", data=buf.getvalue(), file_name="Gold_Mini_PnL_Scorecard.jpg", mime="image/jpeg")
else:
    st.caption("अभी तक कोई ट्रेड पूरा नहीं हुआ है। जैसे ही AI कोई BUY सिग्नल देगा, वह 1 लॉट (100g) की पूंजी दर्ज करके अगली फोटो पर बिक्री व ₹ लाभ/हानि दिखाएगा।")
