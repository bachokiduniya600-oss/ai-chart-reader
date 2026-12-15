import streamlit as st
import pandas as pd
import json
import io
import time
import requests
from datetime import datetime
from google import genai
from PIL import Image, ImageDraw

st.set_page_config(page_title="Gold Mini Pro Radar (MCX)", page_icon="🪙", layout="wide")

st.title("🪙 Gold Mini Pro Radar — स्मार्ट 1-फोटो व 2-फोटो तुलना")
st.caption("1st फोटो डालें तो तुरंत पूरा विश्लेषण मिलेगा; 2nd फोटो डालें तो पिछली फोटो से तुलना + 1 लॉट (100g) ₹ हिसाब + Telegram अलर्ट भी मिलेगा।")

api_key = st.secrets.get("GEMINI_API_KEY", "") or st.secrets.get("GOOGLE_API_KEY", "")
if not api_key:
    api_key = st.sidebar.text_input("🔑 अपनी Google Gemini API Key डालें:", type="password")

tg_token = st.secrets.get("TELEGRAM_TOKEN", "")
tg_chat = st.secrets.get("TELEGRAM_CHAT_ID", "")

def send_tg_alert(text_msg):
    if not tg_token or not tg_chat:
        st.error("⚠️ Secrets में TELEGRAM_TOKEN या TELEGRAM_CHAT_ID खाली है!")
        return False
    try:
        host = "api.telegram.org"
        api_url = f"https://{host}/bot{str(tg_token).strip()}/sendMessage"
        r = requests.post(
            api_url,
            data={"chat_id": str(tg_chat).strip(), "text": text_msg},
            timeout=8
        )
        if r.status_code == 200:
            return True
        else:
            st.error(f"Telegram त्रुटि ({r.status_code}): {r.text}")
            return False
    except Exception as e:
        st.error(f"कनेक्शन त्रुटि: {e}")
        return False

       
      r = requests.post(
            api_url,
            data={"chat_id": str(tg_chat).strip(), "text": text_msg},
            timeout=8
        )
        if r.status_code == 200:
            return True
        else:
            st.error(f"Telegram त्रुटि ({r.status_code}): {r.text}")
            return False
    except Exception as e:
        st.error(f"कनेक्शन त्रुटि: {e}")
        return False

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
    uploaded_img = st.file_uploader("📸 Groww Gold Mini Terminal का स्क्रीनशॉट अपलोड करें", type=["png", "jpg", "jpeg"])
    if uploaded_img is not None:
        curr_img = Image.open(uploaded_img)
        st.image(curr_img, caption="आपकी अपलोड की हुई ताज़ा फोटो", use_container_width=True)

with col2:
    st.subheader("🎯 लाइव विश्लेषण और 1-लॉट ₹ ट्रैकर")

    if st.button("🔔 Telegram अलर्ट टेस्ट करें"):
        if send_tg_alert("✅ बधाई हो! आपका Gold Mini Pro Radar अब आपके @goldniftybot से जुड़ चुका है।"):
            st.success("संदेश सफलतापूर्वक भेज दिया गया है—अपना मोबाइल Telegram चेक करें!")

    if st.session_state.prev_img is not None:
        st.info(f"🔄 **मेमोरी सक्रिय:** पिछली फोटो (**{st.session_state.prev_time}**) सुरक्षित है—बटन दबाते ही नई फोटो की उससे तुलना होगी।")
    else:
        st.caption("ℹ️ **1st फोटो मोड:** पहली फोटो पर भी आपको पूरा फैसला मिलेगा और यह अगली तुलना के लिए सेव हो जाएगी।")

    if st.session_state.active_trade:
        t = st.session_state.active_trade
        st.warning(
            f"⏳ **चल रहा वर्चुअल ट्रेड (1 Lot = 100g):** {t['signal']} (**{t['strike']}**) | "
            f"**Futures Entry:** {t['fut_entry']} (Target: {t['fut_target']} / SL: {t['fut_sl']}) | "
            f"**Option खरीद:** ₹{t['opt_buy']} (**लगी पूंजी: ₹{t['capital']:,}**)"
        )

        ex_col1, ex_col2, ex_col3 = st.columns([1.2, 1, 1])
        with ex_col1:
            manual_sell_ltp = st.number_input("बिक्री Option भाव (LTP ₹):", value=float(t["opt_sl"]), step=5.0, key="m_ltp")
        with ex_col2:
            if st.button("✅ Target Hit (बंद करें)", use_container_width=True):
                closed_t = t.copy()
                sell_val = round(manual_sell_ltp * 10, 2)
                pnl_rs = round(sell_val - float(t["capital"]), 2)
                closed_t["बिक्री भाव (Opt)"] = f"₹{manual_sell_ltp}"
                closed_t["बिक्री मूल्य (₹)"] = f"₹{sell_val:,.0f}"
                closed_t["शुद्ध लाभ/हानि (₹)"] = f"+₹{pnl_rs:,.0f}" if pnl_rs >= 0 else f"-₹{abs(pnl_rs):,.0f}"
                closed_t["परिणाम"] = "✅ TARGET HIT"
                closed_t["बंद समय"] = datetime.now().strftime("%I:%M %p")
                st.session_state.trade_history.append(closed_t)
                st.session_state.active_trade = None
                send_tg_alert(f"🎯 GOLD MINI TARGET HIT! ({t['strike']}) | शुद्ध लाभ: {closed_t['शुद्ध लाभ/हानि (₹)']}")
                st.rerun()
        with ex_col3:
            if st.button("❌ SL Hit (बंद करें)", use_container_width=True):
                closed_t = t.copy()
                sell_val = round(manual_sell_ltp * 10, 2)
                pnl_rs = round(sell_val - float(t["capital"]), 2)
                closed_t["बिक्री भाव (Opt)"] = f"₹{manual_sell_ltp}"
                closed_t["बिक्री मूल्य (₹)"] = f"₹{sell_val:,.0f}"
                closed_t["शुद्ध लाभ/हानि (₹)"] = f"+₹{pnl_rs:,.0f}" if pnl_rs >= 0 else f"-₹{abs(pnl_rs):,.0f}"
                closed_t["परिणाम"] = "❌ SL HIT"
                closed_t["बंद समय"] = datetime.now().strftime("%I:%M %p")
                st.session_state.trade_history.append(closed_t)
                st.session_state.active_trade = None
                send_tg_alert(f"🛑 GOLD MINI SL HIT! ({t['strike']}) | शुद्ध हानि: {closed_t['शुद्ध लाभ/हानि (₹)']}")
                st.rerun()
    if uploaded_img is not None:
        btn_label = "🚀 पिछली फोटो से तुलना करें और फैसला लें" if st.session_state.prev_img is not None else "🚀 इस पहली फोटो का विश्लेषण करें और मेमोरी में सेव करें"
        if st.button(btn_label, type="primary", use_container_width=True):
            if not api_key:
                st.error("⚠️ कृपया API Key डालें।")
            else:
                with st.spinner("AI चार्ट, VWAP, Volume, Option Chain और रुपये का हिसाब निकाल रहा है..."):
                    try:
                        client = genai.Client(api_key=api_key)
                        active_info = json.dumps(st.session_state.active_trade, ensure_ascii=False) if st.session_state.active_trade else "कोई पुराना ट्रेड सक्रिय नहीं है।"
                        has_prev = "हाँ, पहली फोटो पुरानी है और दूसरी फोटो ताज़ा है—दोनों की तुलना करके बदलाव बताएं।" if st.session_state.prev_img is not None else "यह पहली (Single) फोटो है—इसी एक फोटो के आधार पर पूरा विश्लेषण और फैसला दें।"

                        gold_prompt = (
                            "आप MCX Gold Mini (GOLDM) के अनुभवी विश्लेषक हैं। स्क्रीनशॉट में बाईं तरफ 5-Min चार्ट (VWAP, Volume, Regression Channel) और दाईं तरफ Option Chain (Theta, Delta, IV, Call OI, Call LTP, Strike, Put LTP, Put OI) है।\n"
                            f"स्थिति: {has_prev}\n"
                            f"वर्तमान सक्रिय वर्चुअल ट्रेड (1 Lot = 100g, Multiplier = 10): {active_info}\n\n"
                            "नियम: चाहे 1 फोटो हो या 2 फोटो, हर बार पूरा और स्पष्ट फैसला (BUY CALL, BUY PUT, या WAIT) दें। यदि चाल साफ नहीं है या 150 पॉइंट से कम रास्ता है, तो signal में WAIT दें। Gold Mini में 1 Lot = 100g (Option LTP * 10 = कुल रुपये)।\n\n"
                            "केवल वैध JSON फॉर्मेट में जवाब दें:\n"
                            '{"prev_trade_status": "NONE, ACTIVE, TARGET_HIT, या SL_HIT", "curr_option_ltp": 2650.0, "signal": "BUY CALL, BUY PUT, या WAIT", "strike": "जैसे 1,25,500 CE या -", "fut_entry": 125700, "fut_target": 125900, "fut_sl": 125580, "opt_buy_price": 2620.0, "opt_target_price": 2720.0, "opt_sl_price": 2560.0, "analysis_hindi": "6 बिंदुओं में हिंदी विश्लेषण: 1. अंतिम फैसला, 2. पिछली फोटो से तुलना, 3. चार्ट+VWAP+Volume, 4. Option Chain व Greeks, 5. Futures व Option लेवल्स, 6. 1 लॉट (100g) का ₹ हिसाब"}'
                        )

                        contents_list = [gold_prompt]
                        if st.session_state.prev_img is not None:
                            contents_list.append(st.session_state.prev_img)
                        contents_list.append(curr_img)

                        response = None
                        for m_name in ["gemini-3.5-flash-lite", "gemini-2.5-flash", "gemini-3.5-flash"]:
                            try:
                                response = client.models.generate_content(
                                    model=m_name,
                                    contents=contents_list
                                )
                                break
                            except Exception as retry_err:
                                if "503" in str(retry_err) or "UNAVAILABLE" in str(retry_err):
                                    time.sleep(2)
                                    continue
                                else:
                                    raise retry_err

                        if response is None:
                            raise Exception("Google सर्वर पर अभी बहुत अधिक भीड़ है, कृपया 10 सेकंड बाद दोबारा बटन दबाएं।")

                        raw = response.text.strip().replace("```json", "").replace("```", "").strip()
                        res_data = json.loads(raw)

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
                                send_tg_alert(f"📊 GOLD MINI ट्रेड बंद: {closed_t['परिणाम']} ({closed_t['strike']}) | शुद्ध हिसाब: {closed_t['शुद्ध लाभ/हानि (₹)']}")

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
                            send_tg_alert(
                                f"🪙 GOLD MINI अलर्ट!\n"
                                f"सिग्नल: {res_data['signal']} ({res_data['strike']})\n"
                                f"Futures Entry: {res_data['fut_entry']} | Target: {res_data['fut_target']} | SL: {res_data['fut_sl']}\n"
                                f"Option खरीद: ₹{opt_b} (1 Lot पूंजी: ₹{cap_used:,.0f})"
                            )

                        st.session_state.prev_img = curr_img
                        st.session_state.prev_time = datetime.now().strftime("%I:%M %p")
                        st.session_state.gold_verdict = res_data["analysis_hindi"]
                        st.rerun()
                    except Exception as e:
                        st.error(f"त्रुटि आई: {e}")

        if st.session_state.gold_verdict:
            st.markdown(st.session_state.gold_verdict)
    else:
        st.info("👈 बाईं तरफ Groww के Gold Mini Terminal की फोटो अपलोड करें—1st फोटो से भी तुरंत काम होगा और 2nd फोटो पर तुलना भी होगी।")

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
    display_cols = ["समय", "बंद समय", "signal", "strike", "लगी पूंजी (₹)", "बिक्री मूल्य (₹)", "शुद्ध लाभ/हानि (₹)", "परिणाम"]
    hist_df = pd.DataFrame(st.session_state.trade_history)[display_cols]

    wins = len(hist_df[hist_df["परिणाम"].str.contains("TARGET")])
    total = len(hist_df)

    net_pnl = 0.0
    for row in st.session_state.trade_history:
        val_str = row["शुद्ध लाभ/हानि (₹)"].replace("₹", "").replace(",", "").replace("+", "")
        net_pnl += float(val_str)

    pnl_badge = f"+₹{net_pnl:,.0f}" if net_pnl >= 0 else f"-₹{abs(net_pnl):,.0f}"
    st.success(f"🏆 **कुल ट्रेड:** {total} | **जीत:** {wins} | **सटीकता:** {round((wins/total)*100, 1)}% | **कुल शुद्ध ₹ हिसाब:** {pnl_badge}")
    st.dataframe(hist_df, use_container_width=True)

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
