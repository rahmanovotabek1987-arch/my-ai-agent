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

# --- 3 ТА ТИЛ ЛУҒАТИ (Биринчи тил — Ўзбекча) ---
LANGS = {
    "uz": {
        "name": "🇺🇿 Ўзбекча",
        "sidebar_title": "🎓 Илмий Журналлар Платформаси",
        "sidebar_info": (
            "Ушбу тизим илмий мақолаларни **Ўзбекистон ОАК (ВАК)** рўйхатига кирувчи "
            "журналларга жойлаштиришдан олдин текшириш ва AI орқали мос журнал танлаш учун яратилган."
        ),
        "db_status": "📊 База ҳолати:",
        "total_lbl": "Жами журналлар",
        "active_lbl": "Фаол журналлар",
        "milliy_lbl": "Миллий журналлар",
        "xorijiy_lbl": "Хорижий ва бошқалар",
        "source_note": (
            "📌 **Манба:** Журналлар рўйхати Ўзбекистон Республикаси ОАКнинг расмий сайтидан (oak.uz) олинган. "
            "Ушбу илова ОАКнинг расмий ресурси ҳисобланмайди ва мустақил ахборот воситаси сифатида хизмат қилади."
        ),
        "hero_title": "🎓 OAK (ВАК) Журнал Текширувчи ва AI Ассистент",
        "hero_sub": "Илмий журналларни текшириш, шифр бўйича танлаш ва мақола мослигини сунъий интеллект орқали таҳлил қилиш платформаси",
        "menu_title": "📌 Керакли бўлимни танланг:",
        "menu_1": "🔍 1. Журнални ВАК рўйхатидан текшириш",
        "menu_2": "🎯 2. Мавзу ва шифр бўйича танлаш",
        "menu_3": "🤖 3. AI Ассистент ва таҳлил",
        "t1_sub": "Журнал ВАК рўйхатига киритилганми?",
        "t1_ph": "Масалан: Тиббиётда янги кун ёки Профилактическая медицина",
        "t1_found": "✅ Топилди:",
        "t1_journal_unit": "та журнал",
        "t1_type": "Тури",
        "t1_status": "Ҳолати",
        "t1_table": "📊 Жадвал кўринишида кўриш",
        "t1_not_found": "❌ бўйича базада ҳеч нарса топилмади.",
        "t1_hint": "Юқоридаги қидирув катагига журнал номининг бир қисмини ёзинг — тизим уни дарҳол текшириб беради.",
        "t2_sub": "Мавзу ва шифр бўйича мос журналларни топиш",
        "t2_shifr_lbl": "Ихтисослик шифрини танланг:",
        "t2_other": "Бошқа шифр (қўлда киритиш)",
        "t2_other_lbl": "Шифрни ёзинг (масалан, 14.00.21):",
        "t2_topic_lbl": "Мақола ёки илмий ишингизнинг мавзусини киритинг:",
        "t2_topic_ph": "Масалан: Саноат ҳудуди болаларининг антропометрик кўрсаткичлари",
        "t2_btn": "🚀 Мос журналларни тавсия қилиш",
        "t2_warn": "Илтимос, мавзу ва шифрни тўлиқ киритинг!",
        "t2_spin": "База ва AI орқали таҳлил қилиняпти...",
        "t2_res_title": "### 💡 AI Тавсиялари:",
        "t3_sub": "🤖 Менинг AI Агентим",
        "t3_cap": "Исталган саволни беринг ёки мақола/журнал бўйича чуқурроқ маълумот сўранг (интернетдан қидира олади).",
        "t3_ph": "Саволингизни ёзинг...",
        "t3_spin": "Ўйлаяпман...",
    },
    "ru": {
        "name": "🇷🇺 Русский",
        "sidebar_title": "🎓 Платформа научных журналов",
        "sidebar_info": (
            "Данная система создана для проверки научных журналов из перечня **ВАК (ОАК) Узбекистана** "
            "перед публикацией и подбора подходящего журнала с помощью ИИ."
        ),
        "db_status": "📊 Состояние базы:",
        "total_lbl": "Всего журналов",
        "active_lbl": "Активные журналы",
        "milliy_lbl": "Национальные журналы",
        "xorijiy_lbl": "Зарубежные и другие",
        "source_note": (
            "📌 **Источник:** Список журналов взят с официального сайта ВАК Республики Узбекистан (oak.uz). "
            "Данное приложение не является официальным ресурсом ВАК и служит независимым информационным инструментом."
        ),
        "hero_title": "🎓 Проверка журналов ВАК (ОАК) и AI-ассистент",
        "hero_sub": "Платформа для проверки научных журналов, подбора по шифру специальности и анализа соответствия статей с помощью ИИ",
        "menu_title": "📌 Выберите нужный раздел:",
        "menu_1": "🔍 1. Проверка журнала в списке ВАК",
        "menu_2": "🎯 2. Подбор по теме и шифру",
        "menu_3": "🤖 3. AI-ассистент и анализ",
        "t1_sub": "Входит ли журнал в перечень ВАК?",
        "t1_ph": "Например: Тиббиётда янги кун или Профилактическая медицина",
        "t1_found": "✅ Найдено:",
        "t1_journal_unit": "журналов",
        "t1_type": "Тип",
        "t1_status": "Статус",
        "t1_table": "📊 Показать в виде таблицы",
        "t1_not_found": "❌ — в базе ничего не найдено.",
        "t1_hint": "Введите часть названия журнала в поле поиска выше — система проверит его мгновенно.",
        "t2_sub": "Поиск подходящих журналов по теме и шифру",
        "t2_shifr_lbl": "Выберите шифр специальности:",
        "t2_other": "Другой шифр (ввести вручную)",
        "t2_other_lbl": "Введите шифр (например, 14.00.21):",
        "t2_topic_lbl": "Введите тему статьи или научной работы:",
        "t2_topic_ph": "Например: Антропометрические показатели детей промышленной зоны",
        "t2_btn": "🚀 Рекомендовать журналы",
        "t2_warn": "Пожалуйста, укажите тему и шифр!",
        "t2_spin": "Анализ по базе и с помощью ИИ...",
        "t2_res_title": "### 💡 Рекомендации ИИ:",
        "t3_sub": "🤖 Мой AI-агент",
        "t3_cap": "Задайте любой вопрос по статье или журналу (агент умеет искать информацию в интернете).",
        "t3_ph": "Напишите ваш вопрос...",
        "t3_spin": "Думаю...",
    },
    "en": {
        "name": "🇬🇧 English",
        "sidebar_title": "🎓 Scientific Journals Platform",
        "sidebar_info": (
            "This system helps verify journals indexed by **Uzbekistan VAK (OAK)** before submission "
            "and recommend matching journals using AI."
        ),
        "db_status": "📊 Database status:",
        "total_lbl": "Total journals",
        "active_lbl": "Active journals",
        "milliy_lbl": "National journals",
        "xorijiy_lbl": "International & others",
        "source_note": (
            "📌 **Source:** The journal list is sourced from the official website of OAK of Uzbekistan (oak.uz). "
            "This app is an independent informational tool and not an official OAK resource."
        ),
        "hero_title": "🎓 VAK (OAK) Journal Checker & AI Assistant",
        "hero_sub": "Platform for verifying scientific journals, filtering by specialty code, and AI-powered manuscript matching",
        "menu_title": "📌 Select a section:",
        "menu_1": "🔍 1. Check journal in VAK list",
        "menu_2": "🎯 2. Filter by topic & specialty code",
        "menu_3": "🤖 3. AI Assistant & Analysis",
        "t1_sub": "Is the journal indexed by VAK?",
        "t1_ph": "Example: Tibbiyotda yangi kun or Profilakticheskaya meditsina",
        "t1_found": "✅ Found:",
        "t1_journal_unit": "journals",
        "t1_type": "Type",
        "t1_status": "Status",
        "t1_table": "📊 View as table",
        "t1_not_found": "❌ — no results found in the database.",
        "t1_hint": "Enter part of the journal title in the search box above for instant verification.",
        "t2_sub": "Find matching journals by topic and specialty code",
        "t2_shifr_lbl": "Select specialty code:",
        "t2_other": "Other code (enter manually)",
        "t2_other_lbl": "Enter code (e.g., 14.00.21):",
        "t2_topic_lbl": "Enter the topic of your article or research work:",
        "t2_topic_ph": "Example: Anthropometric indicators of children in industrial zones",
        "t2_btn": "🚀 Recommend Journals",
        "t2_warn": "Please enter both topic and specialty code!",
        "t2_spin": "Analyzing database with AI...",
        "t2_res_title": "### 💡 AI Recommendations:",
        "t3_sub": "🤖 My AI Agent",
        "t3_cap": "Ask any question about manuscripts or journals (web search enabled).",
        "t3_ph": "Type your question...",
        "t3_spin": "Thinking...",
    }
}

# 2. Замонавий дизайн (Custom CSS + ВЕРТИКАЛ ЧИРОЙЛИ МЕНЮ)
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
    /* Вертикал менюни чиройли карточка тугмаларга айлантириш */
    div[role="radiogroup"] {
        display: flex;
        flex-direction: column;
        gap: 12px;
        margin-top: 8px;
        margin-bottom: 12px;
    }
    div[role="radiogroup"] > label {
        background: #ffffff;
        border: 1.5px solid #cbd5e1;
        border-radius: 12px;
        padding: 14px 20px !important;
        width: 100%;
        cursor: pointer;
        box-shadow: 0 2px 5px rgba(15, 23, 42, 0.04);
        transition: all 0.2s ease;
    }
    div[role="radiogroup"] > label:hover {
        border-color: #0284c7;
        background: #f0f9ff;
        transform: translateX(4px);
    }
    div[role="radiogroup"] > label:has(input:checked) {
        background: #e0f2fe !important;
        border: 2px solid #0284c7 !important;
        box-shadow: 0 4px 12px rgba(2, 132, 199, 0.16);
    }
    div[role="radiogroup"] > label p {
        font-size: 1.05rem !important;
        font-weight: 600 !important;
        color: #0f172a !important;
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

SHIFRLAR_BASE = [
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
]

# --- ЁН ПАНЕЛЬ (SIDEBAR) + ТИЛ ТАНЛАШ ---
with st.sidebar:
    lang_code = st.selectbox(
        "🌐 Тил / Язык / Language",
        options=["uz", "ru", "en"],
        index=0,  # Биринчи тил автоматик ўзбек тили
        format_func=lambda x: LANGS[x]["name"]
    )
    t = LANGS[lang_code]

    st.markdown("---")
    st.markdown(f"### {t['sidebar_title']}")
    st.info(t["sidebar_info"])
    st.markdown("---")
    st.markdown(f"#### {t['db_status']}")
    st.write(f"• {t['total_lbl']}: **{total_count}**")
    st.write(f"• {t['active_lbl']}: **{active_count}**")
    st.write(f"• {t['milliy_lbl']}: **{milliy_count}**")
    st.write(f"• {t['xorijiy_lbl']}: **{xorijiy_count}**")
    st.markdown("---")
    st.caption(t["source_note"])
    st.caption("© 2026 | AI Илмий Ассистент")
    st.caption("Created by **Raxmanov O.R.**")

# --- ЮҚОРИ БАННЕР ---
st.markdown(f"""
<div class="hero-banner">
    <h1>{t['hero_title']}</h1>
    <p>{t['hero_sub']}</p>
</div>
""", unsafe_allow_html=True)

# --- СТАТИСТИКА КАРТОЧКАЛАРИ ---
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f'<div class="stat-card"><div class="stat-number">{total_count}</div><div class="stat-label">{t["total_lbl"]}</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="stat-card"><div class="stat-number" style="color:#10b981;">{active_count}</div><div class="stat-label">{t["active_lbl"]}</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="stat-card"><div class="stat-number" style="color:#6366f1;">{milliy_count}</div><div class="stat-label">{t["milliy_lbl"]}</div></div>', unsafe_allow_html=True)
with c4:
    st.markdown(f'<div class="stat-card"><div class="stat-number" style="color:#f59e0b;">{xorijiy_count}</div><div class="stat-label">{t["xorijiy_lbl"]}</div></div>', unsafe_allow_html=True)

st.write("")

# --- 3 ТА БЎЛИМ: ВЕРТИКАЛ ВА КЎЗГА ТАШЛАНАДИГАН МЕНЮ ---
st.markdown(f"### {t['menu_title']}")
menu_options = [t["menu_1"], t["menu_2"], t["menu_3"]]

selected_section = st.radio(
    "menu_selector",
    options=menu_options,
    index=0,
    label_visibility="collapsed"
)

st.markdown("---")

# ==========================================
# 1-БЎЛИМ: ЖУРНАЛНИ ВАК БАЗАСИДАН ТЕКШИРИШ
# ==========================================
if selected_section == menu_options[0]:
    st.subheader(t["t1_sub"])
    search_query = st.text_input(
        "search",
        placeholder=t["t1_ph"],
        label_visibility="collapsed"
    )

    if search_query:
        q = search_query.strip().lower()
        results = [row for row in vak_data if q in row["Nomi"].lower()]

        if results:
            st.success(f"{t['t1_found']} **{len(results)}** {t['t1_journal_unit']}")
            for r in results:
                st.markdown(f"""
                <div class="journal-card">
                    <div class="journal-title">📘 {r['Nomi']}</div>
                    <span class="badge badge-type">{t['t1_type']}: {r['Turi']}</span>
                    <span class="badge badge-active">{t['t1_status']}: {r['Holati']}</span>
                </div>
                """, unsafe_allow_html=True)

            with st.expander(t["t1_table"]):
                st.dataframe(results, use_container_width=True)
        else:
            st.error(f"«{search_query}» {t['t1_not_found']}")
    else:
        st.info(t["t1_hint"])

# ==========================================
# 2-БЎЛИМ: МАВЗУ ВА ШИФР БЎЙИЧА ТАВСИЯ
# ==========================================
elif selected_section == menu_options[1]:
    st.subheader(t["t2_sub"])

    shifr_list = SHIFRLAR_BASE + [t["t2_other"]]
    col1, col2 = st.columns(2)
    with col1:
        selected_shifr = st.selectbox(t["t2_shifr_lbl"], shifr_list)
        if selected_shifr == t["t2_other"]:
            final_shifr = st.text_input(t["t2_other_lbl"])
        else:
            final_shifr = selected_shifr

    with col2:
        mavzu = st.text_input(
            t["t2_topic_lbl"],
            placeholder=t["t2_topic_ph"]
        )

    if st.button(t["t2_btn"], type="primary", use_container_width=True):
        if not mavzu or not final_shifr:
            st.warning(t["t2_warn"])
        else:
            with st.spinner(t["t2_spin"]):
                jurnallar_matni = "\n".join([f"- {j['Nomi']} ({j['Turi']}, {j['Holati']})" for j in vak_data[:100]])
                prompt = (
                    f"Менда қуйидаги мақола ёки илмий иш мавзуси бор:\n"
                    f"Мавзу: {mavzu}\n"
                    f"Шифр: {final_shifr}\n\n"
                    f"Қуйидаги Ўзбекистон ОАК (ВАК) тиббиёт журналлари базасидан ушбу мавзу ва шифрга энг мос келадиганларини танлаб бер. "
                    f"Ҳар бири нега мос келишини қисқача изоҳлаб бер:\n{jurnallar_matni}"
                )
                xabarlar = [HumanMessage(content=prompt)]
                javob = llm_with_tools.invoke(xabarlar)
                st.markdown(t["t2_res_title"])
                st.markdown(clean_text(javob.content))

# ==========================================
# 3-БЎЛИМ: AI АССИСТЕНТ (Чат-бот)
# ==========================================
elif selected_section == menu_options[2]:
    st.subheader(t["t3_sub"])
    st.caption(t["t3_cap"])

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if savol := st.chat_input(t["t3_ph"]):
        st.session_state.messages.append({"role": "user", "content": savol})
        with st.chat_message("user"):
            st.markdown(savol)

        with st.chat_message("assistant"):
            with st.spinner(t["t3_spin"]):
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