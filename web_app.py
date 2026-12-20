import os
import openpyxl
import streamlit as st
from my_agent import llm_with_tools, tools_map, clean_text
from langchain_core.messages import HumanMessage, ToolMessage

# 1. Саҳифа созламалари
st.set_page_config(
    page_title="OAK (ВАК) Журнал Текширувчи",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 2. Замонавий дизайн (Custom CSS)
st.markdown("""
<style>
    .main {
        background-color: #f8fafc;
    }
    .hero-banner {
        background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 50%, #0284c7 100%);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        color: white;
        margin-bottom: 1.5rem;
        box-shadow: 0 10px 25px -5px rgba(15, 23, 42, 0.2);
    }
    .hero-banner h1 {
        color: white !important;
        margin: 0;
        font-size: 2rem;
        font-weight: 700;
    }
    .hero-banner p {
        color: #e0f2fe;
        margin-top: 0.5rem;
        margin-bottom: 0;
        font-size: 1.05rem;
    }
    .stat-card {
        background: white;
        padding: 1.2rem;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
        text-align: center;
    }
    .stat-number {
        font-size: 1.8rem;
        font-weight: 700;
        color: #0284c7;
    }
    .stat-label {
        font-size: 0.9rem;
        color: #64748b;
        margin-top: 4px;
    }
    .journal-card {
        background: white;
        padding: 1.2rem 1.5rem;
        border-radius: 12px;
        border-left: 5px solid #10b981;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
        margin-bottom: 0.8rem;
    }
    .journal-title {
        font-size: 1.15rem;
        font-weight: 600;
        color: #0f172a;
        margin-bottom: 0.4rem;
    }
    .badge {
        display: inline-block;
        padding: 0.25rem 0.7rem;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
        margin-right: 0.5rem;
    }
    .badge-active {
        background-color: #dcfce7;
        color: #166534;
    }
    .badge-type {
        background-color: #e0f2fe;
        color: #075985;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
        background-color: white;
        padding: 8px;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 10px 18px;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# --- БАЗАНИ ЮКЛАШ ФУНКЦИЯСИ ---
@st.cache_data
def load_vak_data(file_path="vak_tibbiyot.xlsx"):
    if not os.path.exists(file_path):
        return []
    wb = openpyxl.load_workbook(file_path, data_only=True)
    ws = wb.active
    data = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        nomi = str(row[0] or "").strip()
        turi = str(row[1] or "").strip()
        holati = str(row[2] or "").strip()
        if nomi:
            data.append({"Nomi": nomi, "Turi": turi, "Holati": holati})
    return data

vak_data = load_vak_data()

# Статистикани ҳисоблаш
total_count = len(vak_data)
active_count = sum(1 for x in vak_data if "faol" in x["Holati"].lower() or "фаол" in x["Holati"].lower())
milliy_count = sum(1 for x in vak_data if "milliy" in x["Turi"].lower() or "миллий" in x["Turi"].lower())
xorijiy_count = total_count - milliy_count

SHIFRLAR = [
    "14.00.01 - Акушерлик ва гинекология",
    "14.00.02 - Морфология",
    "14.00.03 - Эндокринология",
    "14.00.05 - Ички касалликлар",
    "14.00.09 - Педиатрия",
    "14.00.13 - Неврология",
    "14.00.18 - Психиатрия ва наркология",
    "14.00.19 - Клиник радиология (УТТ ва б.)",
    "14.00.27 - Хирургия",
    "14.00.33 - Жамият саломатлиги. Соғлиқни сақлашда менежмент",
    "14.00.35 - Болалар хирургияси",
    "Бошқа шифр (қўлда киритиш)"
]

# --- ЁН ПАНЕЛЬ (SIDEBAR) ---
with st.sidebar:
    st.markdown("### 🎓 Илмий Журналлар Платформаси")
    st.info(
        "Ушбу тизим илмий мақолаларни **Ўзбекистон ОАК (ВАК)** рўйхатига кирувчи "
        "журналларга жойлаштиришдан олдин текшириш ва AI орқали мос журнал танлаш учун яратилган."
    )
    st.markdown("---")
    st.markdown("#### 📊 База ҳолати:")
    st.write(f"• Жами журналлар: **{total_count}** та")
    st.write(f"• Фаол ҳолатда: **{active_count}** та")
    st.write(f"• Миллий: **{milliy_count}** та")
    st.write(f"• Хорижий/бошқа: **{xorijiy_count}** та")
    st.markdown("---")
    st.caption(
        "📌 **Манба:** Журналлар рўйхати Ўзбекистон Республикаси ОАКнинг расмий сайтидан (oak.uz) олинган. "
        "Ушбу илова ОАКнинг расмий ресурси ҳисобланмайди ва мустақил ахборот воситаси сифатида хизмат қилади."
    )
    st.caption("© 2026 | AI Илмий Ассистент")
    st.caption("Created by **Raxmanov O.R.**")

# --- ЮҚОРИ БАННЕР ---
st.markdown("""
<div class="hero-banner">
    <h1>🎓 OAK (ВАК) Журнал Текширувчи ва AI Ассистент</h1>
    <p>Илмий журналларни текшириш, шифр бўйича танлаш ва мақола мослигини сунъий интеллект орқали таҳлил қилиш платформаси</p>
</div>
""", unsafe_allow_html=True)

# --- СТАТИСТИКА КАРТОЧКАЛАРИ ---
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f'<div class="stat-card"><div class="stat-number">{total_count}</div><div class="stat-label">Жами журналлар</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="stat-card"><div class="stat-number" style="color:#10b981;">{active_count}</div><div class="stat-label">Фаол журналлар</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="stat-card"><div class="stat-number" style="color:#6366f1;">{milliy_count}</div><div class="stat-label">Миллий журналлар</div></div>', unsafe_allow_html=True)
with c4:
    st.markdown(f'<div class="stat-card"><div class="stat-number" style="color:#f59e0b;">{xorijiy_count}</div><div class="stat-label">Хорижий ва бошқалар</div></div>', unsafe_allow_html=True)

st.write("")

# --- 3 ТА АЛОҲИДА БЎЛИМ (TABS) ---
tab1, tab2, tab3 = st.tabs([
    "🔍 1. Журнални ВАК рўйхатидан текшириш",
    "🎯 2. Мавзу ва шифр бўйича танлаш",
    "🤖 3. AI Ассистент ва таҳлил"
])

# ==========================================
# 1-БЎЛИМ: ЖУРНАЛНИ ВАК БАЗАСИДАН ТЕКШИРИШ
# ==========================================
with tab1:
    st.subheader("Журнал ВАК рўйхатига киритилганми?")
    search_query = st.text_input(
        "Журнал номини киритинг:",
        placeholder="Масалан: Тиббиётда янги кун ёки Профилактическая медицина",
        label_visibility="collapsed"
    )

    if search_query:
        q = search_query.strip().lower()
        results = [row for row in vak_data if q in row["Nomi"].lower()]

        if results:
            st.success(f"✅ Топилди: **{len(results)}** та журнал")
            for r in results:
                st.markdown(f"""
                <div class="journal-card">
                    <div class="journal-title">📘 {r['Nomi']}</div>
                    <span class="badge badge-type">Тури: {r['Turi']}</span>
                    <span class="badge badge-active">Ҳолати: {r['Holati']}</span>
                </div>
                """, unsafe_allow_html=True)

            with st.expander("📊 Жадвал кўринишида кўриш"):
                st.dataframe(results, use_container_width=True)
        else:
            st.error(f"❌ «{search_query}» бўйича базада ҳеч нарса топилмади.")
    else:
        st.info("Юқоридаги қидирув катагига журнал номининг бир қисмини ёзинг — тизим уни дарҳол текшириб беради.")

# ==========================================
# 2-БЎЛИМ: МАВЗУ ВА ШИФР БЎЙИЧА ТАВСИЯ
# ==========================================
with tab2:
    st.subheader("Мавзу ва шифр бўйича мос журналларни топиш")

    col1, col2 = st.columns(2)
    with col1:
        selected_shifr = st.selectbox("Ихтисослик шифрини танланг:", SHIFRLAR)
        if selected_shifr == "Бошқа шифр (қўлда киритиш)":
            final_shifr = st.text_input("Шифрни ёзинг (масалан, 14.00.21):")
        else:
            final_shifr = selected_shifr

    with col2:
        mavzu = st.text_input(
            "Мақола мавзусини киритинг:",
            placeholder="Масалан: Саноат ҳудуди болаларининг антропометрик кўрсаткичлари"
        )

    if st.button("🚀 Мос журналларни тавсия қилиш", type="primary", use_container_width=True):
        if not mavzu or not final_shifr:
            st.warning("Илтимос, мавзу ва шифрни тўлиқ киритинг!")
        else:
            with st.spinner("База ва AI орқали таҳлил қилиняпти..."):
                jurnallar_matni = "\n".join([f"- {j['Nomi']} ({j['Turi']}, {j['Holati']})" for j in vak_data[:100]])
                prompt = (
                    f"Менда қуйидаги илмий мақола мавзуси бор:\n"
                    f"Мавзу: {mavzu}\n"
                    f"Шифр: {final_shifr}\n\n"
                    f"Қуйидаги Ўзбекистон ОАК (ВАК) тиббиёт журналлари базасидан ушбу мавзу ва шифрга энг мос келадиганларини танлаб бер. "
                    f"Ҳар бири нега мос келишини қисқача изоҳлаб бер:\n{jurnallar_matni}"
                )
                xabarlar = [HumanMessage(content=prompt)]
                javob = llm_with_tools.invoke(xabarlar)
                st.markdown("### 💡 AI Тавсиялари:")
                st.markdown(clean_text(javob.content))

# ==========================================
# 3-БЎЛИМ: AI АССИСТЕНТ (Чат-бот)
# ==========================================
with tab3:
    st.subheader("🤖 Менинг AI Агентим")
    st.caption("Исталган саволни беринг ёки мақола/журнал бўйича чуқурроқ маълумот сўранг (интернетдан қидира олади).")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if savol := st.chat_input("Саволингизни ёзинг..."):
        st.session_state.messages.append({"role": "user", "content": savol})
        with st.chat_message("user"):
            st.markdown(savol)

        with st.chat_message("assistant"):
            with st.spinner("Ўйлаяпман..."):
                xabarlar = [HumanMessage(content=savol)]
                javob = llm_with_tools.invoke(xabarlar)
                xabarlar.append(javob)

                if javob.tool_calls:
                    for call in javob.tool_calls:
                        nomi = call["name"]
                        qiymatlar = call["args"]
                        natija = tools_map[nomi].invoke(qiymatlar)
                        xabarlar.append(ToolMessage(content=str(natija), tool_call_id=call["id"]))

                    yakuniy = llm_with_tools.invoke(xabarlar)
                    matn = clean_text(yakuniy.content)
                else:
                    matn = clean_text(javob.content)

                st.markdown(matn)
                st.session_state.messages.append({"role": "assistant", "content": matn})