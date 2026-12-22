import os
import re
from datetime import datetime
from difflib import SequenceMatcher

import openpyxl
import pandas as pd
import streamlit as st
from langchain_core.messages import HumanMessage, ToolMessage
from my_agent import clean_text, llm_with_tools, tools_map

# 1. Саҳифа созламалари
st.set_page_config(
    page_title="ОАК (ВАК) Журнал Текширувчи",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 2. CSS — Бўлим номларини катталаштириш ва дизайн
st.markdown(
    """
<style>
div[role="radiogroup"] label {
    padding: 6px 10px !important;
    border-radius: 8px;
    transition: background 0.2s;
}
div[role="radiogroup"] label:hover {
    background: rgba(30, 64, 175, 0.08);
}
div[role="radiogroup"] label p {
    font-size: 18px !important;
    font-weight: 600 !important;
    line-height: 1.4 !important;
}
.hero-box {
    background: linear-gradient(135deg, #0f172a 0%, #1d4ed8 100%);
    color: white;
    padding: 24px 28px;
    border-radius: 14px;
    margin-bottom: 18px;
}
.hero-box h1 {
    margin: 0 0 6px 0;
    font-size: 28px;
    color: white;
}
.hero-box p {
    margin: 0;
    opacity: 0.92;
    font-size: 15px;
}
.stat-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 16px;
    text-align: center;
    box-shadow: 0 1px 3px rgba(0,0,0,0.04);
}
.stat-num {
    font-size: 28px;
    font-weight: 700;
    margin-bottom: 4px;
}
.stat-lbl {
    font-size: 13px;
    color: #475569;
    font-weight: 500;
}
.journal-card {
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-left: 5px solid #1d4ed8;
    border-radius: 10px;
    padding: 14px 18px;
    margin-bottom: 12px;
}
.journal-card-removed {
    border-left-color: #dc2626;
    background: #fef2f2;
}
.badge-active {
    background: #dcfce7;
    color: #166534;
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 13px;
    font-weight: 600;
}
.badge-removed {
    background: #fee2e2;
    color: #991b1b;
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 13px;
    font-weight: 600;
}
</style>
""",
    unsafe_allow_html=True,
)

# 3. 3 та тил луғати (Биринчи тил — Ўзбекча)
LANGS = {
    "uz": {
        "name": "🇺🇿 Ўзбекча",
        "sidebar_title": "🎓 Илмий Журналлар Платформаси",
        "sidebar_info": (
            "Ушбу тизим илмий мақолаларни **Ўзбекистон ОАК (ВАК)** рўйхатига кирувчи "
            "журналларга жойлаштиришдан олдин текшириш ва AI орқали мос журнал танлаш учун яратилган."
        ),
        "hero_title": "🎓 ОАК (ВАК) Журнал Текширувчи ва AI Ассистент",
        "hero_sub": "Илмий журналларни текшириш, шифр бўйича танлаш ва мақола мослигини сунъий интеллект орқали таҳлил қилиш платформаси",
        "date_label": "📅 Маълумотлар манбаси: oak.uz дан {date} санада олинган (янгиланишлар бўлиши мумкин — расмий сайтда қайта текширинг).",
        "source_note": (
            "📌 **Манба:** Журналлар рўйхати Ўзбекистон Республикаси ОАКнинг расмий сайтидан "
            "([oak.uz](https://oak.uz/)) олинган. Ушбу илова ОАКнинг расмий ресурси ҳисобланмайди "
            "ва мустақил ахборот воситаси сифатида хизмат қилади."
        ),
        "total_lbl": "Жами журналлар",
        "active_lbl": "Фаол журналлар",
        "milliy_lbl": "Миллий журналлар",
        "xorijiy_lbl": "Хорижий журналлар",
        "other_lbl": "Халқаро / Бошқа",
        "menu_title": "📌 Керакли бўлимни танланг:",
        "tabs": [
            "🔍 1. Журнални ВАК рўйхатидан текшириш",
            "🎯 2. Мавзу ва шифр бўйича танлаш",
            "🤖 3. AI Ассистент ва таҳлил",
        ],
        "search_title": "Журнал ВАК рўйхатига киритилганми?",
        "search_placeholder": "Номи (кирилл/лотин) ёки ISSN ёзинг... Масалан: Тиббиётда янги кун, Tibbiyot, 2181-712X",
        "search_hint": "Юқоридаги қидирув катакчасига журнал номининг бир қисмини (кирилл ёки лотинда, кичик имло хатоси билан ҳам) ёки ISSN рақамини ёзинг.",
        "not_found": "Бундай журнал топилмади. Бошқачароқ ёзиб кўринг ёки ISSN бўйича қидиринг.",
        "found_count": "Топилган натижалар: {n} та",
        "lbl_code": "Ихтисослик шифри",
        "lbl_status": "Ҳолати",
        "lbl_date": "Рўйхатга кирган санаси",
        "lbl_issn": "ISSN",
        "lbl_type": "Тури / Ҳудуди",
        "lbl_link": "Расмий манба",
        "status_active": "Фаол",
        "status_removed": "Чиқарилган",
        "filter_title": "Мавзу ва ихтисослик шифри бўйича мос журнал танлаш",
        "filter_code": "Мавжуд шифрлардан танланг:",
        "filter_topic": "Мақола номи ёки илмий ишингиз мавзусини киритинг:",
        "filter_topic_ph": "Масалан: Болаларнинг антропометрик кўрсаткичлари / анатомия / педиатрия",
        "all_codes": "Барча шифрлар",
        "no_match": "Мос журнал топилмади. Қисқароқ калит сўз ёки бошқа шифр танлаб кўринг.",
        "ai_title": "AI Ассистент ва мақола мослигини таҳлил қилиш",
        "ai_placeholder": "Мақола мавзуси, шифри ёки саволингизни ёзинг...",
        "ai_btn": "Таҳлил қилиш",
        "ai_thinking": "AI таҳлил қилмоқда...",
    },
    "ru": {
        "name": "🇷🇺 Русский",
        "sidebar_title": "🎓 Платформа научных журналов",
        "sidebar_info": (
            "Система предназначена для проверки научных журналов по перечню **ВАК (ОАК) Узбекистана** "
            "и подбора подходящего издания с помощью ИИ."
        ),
        "hero_title": "🎓 Проверка журналов ОАК (ВАК) и AI-ассистент",
        "hero_sub": "Проверка журналов, подбор по шифру специальности и анализ соответствия статьи с помощью ИИ",
        "date_label": "📅 Источник данных: получено с oak.uz ({date}). Перечень может обновляться — проверяйте на официальном сайте.",
        "source_note": (
            "📌 **Источник:** Перечень журналов взят с официального сайта ВАК РУз "
            "([oak.uz](https://oak.uz/)). Приложение не является официальным ресурсом ВАК."
        ),
        "total_lbl": "Всего журналов",
        "active_lbl": "Активные",
        "milliy_lbl": "Национальные",
        "xorijiy_lbl": "Зарубежные",
        "other_lbl": "Междунар. / Прочие",
        "menu_title": "📌 Выберите раздел:",
        "tabs": [
            "🔍 1. Проверить журнал в перечне ВАК",
            "🎯 2. Подбор по теме и шифру",
            "🤖 3. AI-ассистент и анализ",
        ],
        "search_title": "Входит ли журнал в перечень ВАК?",
        "search_placeholder": "Название (кириллица/латиница) или ISSN... Например: Профилактическая медицина, 2181-712X",
        "search_hint": "Введите часть названия (на кириллице или латинице, допускаются опечатки) или номер ISSN.",
        "not_found": "Журнал не найден. Попробуйте изменить запрос или искать по ISSN.",
        "found_count": "Найдено результатов: {n}",
        "lbl_code": "Шифр специальности",
        "lbl_status": "Статус",
        "lbl_date": "Дата включения",
        "lbl_issn": "ISSN",
        "lbl_type": "Тип / Регион",
        "lbl_link": "Официальный источник",
        "status_active": "Активен",
        "status_removed": "Исключён",
        "filter_title": "Подбор журнала по теме и шифру специальности",
        "filter_code": "Выберите из доступных шифров:",
        "filter_topic": "Введите название статьи или тему исследования:",
        "filter_topic_ph": "Например: Антропометрические показатели детей / анатомия / педиатрия",
        "all_codes": "Все шифры",
        "no_match": "Подходящий журнал не найден. Попробуйте другое ключевое слово или шифр.",
        "ai_title": "AI-ассистент и анализ соответствия статьи",
        "ai_placeholder": "Введите тему статьи, шифр или ваш вопрос...",
        "ai_btn": "Анализировать",
        "ai_thinking": "ИИ анализирует...",
    },
    "en": {
        "name": "🇬🇧 English",
        "sidebar_title": "🎓 Academic Journals Platform",
        "sidebar_info": (
            "Verify scientific journals against the **Uzbekistan OAK (VAK)** list "
            "and find the right journal using AI."
        ),
        "hero_title": "🎓 OAK (VAK) Journal Checker & AI Assistant",
        "hero_sub": "Check journal eligibility, filter by specialty code, and analyze article fit with AI",
        "date_label": "📅 Data source: retrieved from oak.uz on {date}. The list may change — always double-check on the official site.",
        "source_note": (
            "📌 **Source:** Journal list obtained from the official OAK site "
            "([oak.uz](https://oak.uz/)). This app is an independent informational tool."
        ),
        "total_lbl": "Total journals",
        "active_lbl": "Active",
        "milliy_lbl": "National",
        "xorijiy_lbl": "Foreign",
        "other_lbl": "Intl / Other",
        "menu_title": "📌 Choose a section:",
        "tabs": [
            "🔍 1. Check journal in VAK list",
            "🎯 2. Filter by topic & code",
            "🤖 3. AI Assistant & analysis",
        ],
        "search_title": "Is this journal in the VAK list?",
        "search_placeholder": "Name (Cyrillic/Latin) or ISSN... e.g., Tibbiyot, 2181-712X",
        "search_hint": "Enter part of the journal name (Cyrillic or Latin, typo-tolerant) or its ISSN.",
        "not_found": "No matching journal found. Try a different spelling or search by ISSN.",
        "found_count": "Results found: {n}",
        "lbl_code": "Specialty code",
        "lbl_status": "Status",
        "lbl_date": "Date included",
        "lbl_issn": "ISSN",
        "lbl_type": "Type / Region",
        "lbl_link": "Official source",
        "status_active": "Active",
        "status_removed": "Removed",
        "filter_title": "Find a journal by topic and specialty code",
        "filter_code": "Choose from available codes:",
        "filter_topic": "Enter your article title or research topic:",
        "filter_topic_ph": "e.g., Anthropometric indicators of children / anatomy / pediatrics",
        "all_codes": "All codes",
        "no_match": "No matching journal found. Try a shorter keyword or another code.",
        "ai_title": "AI Assistant & article fit analysis",
        "ai_placeholder": "Enter your article topic, code, or question...",
        "ai_btn": "Analyze",
        "ai_thinking": "AI is analyzing...",
    },
}

# 4. Тиббиёт йўналишининг стандарт ОАК шифрлари (рўйхат ҳеч қачон бўш қолмайди)
STANDARD_MED_CODES = [
    "14.00.01 — Акушерлик ва гинекология",
    "14.00.02 — Морфология",
    "14.00.03 — Эндокринология",
    "14.00.04 — Оториноларингология",
    "14.00.05 — Ички касалликлар",
    "14.00.06 — Кардиология",
    "14.00.07 — Гигиена",
    "14.00.09 — Педиатрия",
    "14.00.10 — Юқумли касалликлар",
    "14.00.11 — Дерматология ва венерология",
    "14.00.13 — Неврология",
    "14.00.14 — Онкология",
    "14.00.15 — Патологик анатомия",
    "14.00.16 — Нормал ва патологик физиология",
    "14.00.17 — Фармакология ва клиник фармакология",
    "14.00.18 — Психиатрия ва наркология",
    "14.00.19 — Клиник радиология",
    "14.00.21 — Стоматология",
    "14.00.22 — Травматология ва ортопедия",
    "14.00.24 — Суд тиббиёти",
    "14.00.26 — Фтизиатрия",
    "14.00.27 — Хирургия",
    "14.00.29 — Гематология ва трансфузиология",
    "14.00.30 — Эпидемиология",
    "14.00.31 — Урология",
    "14.00.33 — Жамоат саломатлиги. Соғлиқни сақлашда менежмент",
    "14.00.35 — Болалар хирургияси",
    "14.00.36 — Аллергология ва иммунология",
    "14.00.37 — Анестезиология ва реаниматология",
    "14.00.38 — Спорт тиббиёти",
    "14.00.40 — Шошилинч тиббиёт",
    "14.00.41 — Халқ табобати",
    "14.00.43 — Профилактик тиббиёт",
]

# 5. Кирилл <-> Лотин транслитерация ва имло хатоси билан қидириш
CYR_TO_LAT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo",
    "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "x", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh",
    "ъ": "", "ы": "i", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    "ў": "o", "қ": "q", "ғ": "g", "ҳ": "h",
}

def normalize_text(text: str) -> str:
    if not text:
        return ""
    s = str(text).lower().strip()
    out = [CYR_TO_LAT.get(ch, ch) for ch in s]
    s = "".join(out)
    s = re.sub(r"[ʻ’‘`']", "", s)
    s = re.sub(r"\s+", " ", s)
    return s

def normalize_issn(text: str) -> str:
    return re.sub(r"[^0-9xX]", "", str(text or "")).lower()

def fuzzy_match(query_norm: str, target_norm: str) -> float:
    if not query_norm or not target_norm:
        return 0.0
    if query_norm in target_norm:
        return 1.0
    q_words = query_norm.split()
    t_words = target_norm.split()
    if not q_words or not t_words:
        return 0.0
    best_scores = [
        max((SequenceMatcher(None, qw, tw).ratio() for tw in t_words), default=0.0)
        for qw in q_words
    ]
    return sum(best_scores) / len(best_scores)

# 6. Excel базани юклаш
DATA_FILE = "vak_tibbiyot.xlsx"

def find_col(columns, keywords):
    for col in columns:
        col_low = normalize_text(str(col))
        for kw in keywords:
            if normalize_text(kw) in col_low:
                return col
    return None

@st.cache_data
def load_database(path: str):
    if not os.path.exists(path):
        return pd.DataFrame(), "номаълум", {}
    mtime = os.path.getmtime(path)
    updated_date = datetime.fromtimestamp(mtime).strftime("%d.%m.%Y")
    df = pd.read_excel(path, engine="openpyxl").fillna("")
    cols = list(df.columns)

    # Шифр устунини ҳам номига қараб, ҳам ичида 00.00.00 шакли борлигига қараб топамиз
    code_col = find_col(cols, ["шифр", "ихтисослик", "код", "special", "code", "shifr", "ixtisos"])
    if not code_col:
        for col in cols:
            sample = " ".join(df[col].astype(str).head(50))
            if re.search(r"\d{2}\.\d{2}\.\d{2}", sample):
                code_col = col
                break

    col_map = {
        "name": find_col(cols, ["журнал", "номи", "название", "journal", "name"]) or cols[0],
        "code": code_col,
        "status": find_col(cols, ["ҳолат", "холат", "статус", "status", "holat"]),
        "date": find_col(cols, ["сана", "дата", "кирган", "йил", "date", "year", "sana"]),
        "issn": find_col(cols, ["issn"]),
        "type": find_col(cols, ["тури", "ҳудуд", "худуд", "мамлакат", "давлат", "тип", "регион", "country", "type", "tur"]),
        "link": find_col(cols, ["манба", "ҳавола", "хавола", "url", "link", "сайт", "ссылка"]),
    }
    return df, updated_date, col_map

df, db_date, col_map = load_database(DATA_FILE)

# Мавжуд шифрлар рўйхатини шакллантириш (Excel'дагилар + стандарт тиббиёт шифрлари)
def get_available_codes(dataframe: pd.DataFrame):
    codes_set = set()
    if not dataframe.empty:
        for col in dataframe.columns:
            for val in dataframe[col].astype(str):
                found = re.findall(r"\d{2}\.\d{2}\.\d{2}", val)
                for f in found:
                    codes_set.add(f)

    result = list(STANDARD_MED_CODES)
    existing_nums = {c.split("—")[0].strip() for c in result}
    for code in sorted(codes_set):
        if code not in existing_nums:
            result.append(code)
    return result

available_codes = get_available_codes(df)

# Статистикани ҳисоблаш
total_cnt = len(df)
active_cnt = 0
milliy_cnt = 0
xorijiy_cnt = 0
other_cnt = 0

if not df.empty:
    if col_map["status"]:
        st_series = df[col_map["status"]].astype(str).apply(normalize_text)
        removed_mask = st_series.str.contains("chiqar|isklyuch|noakt|bekor|removed|inactive|yopil|tugatil", na=False)
        active_cnt = int((~removed_mask).sum())
    else:
        active_cnt = total_cnt

    if col_map["type"]:
        t_series = df[col_map["type"]].astype(str).apply(normalize_text)
        is_milliy = t_series.str.contains("milliy|ozbek|uzbek|uzb|mahalliy|национ|нац", na=False)
        is_xorijiy = t_series.str.contains("xorij|zarub|foreign|sng|ross|mdh|turk|germ|aqsh|usa|eu|uk", na=False)
        milliy_cnt = int(is_milliy.sum())
        xorijiy_cnt = int((is_xorijiy & ~is_milliy).sum())
        other_cnt = int(total_cnt - milliy_cnt - xorijiy_cnt)
    else:
        other_cnt = total_cnt

# 7. Чап ён панель (тоза, такрорий рақамларсиз)
with st.sidebar:
    lang_code = st.selectbox(
        "🌐 Тил / Язык / Language",
        options=list(LANGS.keys()),
        format_func=lambda k: LANGS[k]["name"],
        index=0,
    )
    T = LANGS[lang_code]
    st.markdown(f"### {T['sidebar_title']}")
    st.info(T["sidebar_info"])
    st.divider()
    st.markdown(T["source_note"])
    st.caption("© 2026 | AI Илмий Ассистент  \nCreated by Raxmanov O.R.")

# 8. Юқори баннер ва рўйхат санаси
st.markdown(
    f"""
<div class="hero-box">
    <h1>{T['hero_title']}</h1>
    <p>{T['hero_sub']}</p>
</div>
""",
    unsafe_allow_html=True,
)
st.caption(T["date_label"].format(date=db_date))

# 9. Статистика карточкалари
c1, c2, c3, c4, c5 = st.columns(5)
for col, num, lbl, color in [
    (c1, total_cnt, T["total_lbl"], "#0f172a"),
    (c2, active_cnt, T["active_lbl"], "#16a34a"),
    (c3, milliy_cnt, T["milliy_lbl"], "#1d4ed8"),
    (c4, xorijiy_cnt, T["xorijiy_lbl"], "#d97706"),
    (c5, other_cnt, T["other_lbl"], "#64748b"),
]:
    with col:
        st.markdown(
            f"""
            <div class="stat-card">
                <div class="stat-num" style="color:{color};">{num}</div>
                <div class="stat-lbl">{lbl}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown("")

# 10. Катта бўлим танлаш
selected_tab = st.radio(
    T["menu_title"],
    options=T["tabs"],
    horizontal=False,
)

st.divider()

# Журнал карточкасини чиқариш
def render_journal_card(row, T, col_map):
    name = str(row.get(col_map["name"], "—"))
    code = str(row.get(col_map["code"], "")).strip() if col_map["code"] else ""
    if not code:
        # Агар code устуни бўш бўлса, бутун қатордан шифрни излаб кўрамиз
        all_txt = " ".join(str(v) for v in row.values)
        found = re.findall(r"\d{2}\.\d{2}\.\d{2}", all_txt)
        code = ", ".join(sorted(set(found))) if found else "—"

    raw_status = str(row.get(col_map["status"], "")) if col_map["status"] else ""
    date_val = str(row.get(col_map["date"], "—")) if col_map["date"] else "—"
    issn_val = str(row.get(col_map["issn"], "—")) if col_map["issn"] else "—"
    type_val = str(row.get(col_map["type"], "—")) if col_map["type"] else "—"
    link_val = str(row.get(col_map["link"], "")).strip() if col_map["link"] else ""
    if not link_val.startswith("http"):
        link_val = "https://oak.uz/"

    st_norm = normalize_text(raw_status)
    is_removed = any(k in st_norm for k in ["chiqar", "isklyuch", "noakt", "bekor", "removed", "inactive", "yopil"])
    card_cls = "journal-card journal-card-removed" if is_removed else "journal-card"
    badge = (
        f'<span class="badge-removed">🔴 {T["status_removed"]}</span>'
        if is_removed
        else f'<span class="badge-active">🟢 {T["status_active"]}</span>'
    )

    st.markdown(
        f"""
        <div class="{card_cls}">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                <h4 style="margin:0; font-size:18px; color:#0f172a;">{name}</h4>
                {badge}
            </div>
            <div style="margin-top:8px; font-size:14px; color:#334155; line-height:1.7;">
                <b>{T['lbl_code']}:</b> {code or '—'} &nbsp;|&nbsp;
                <b>{T['lbl_issn']}:</b> {issn_val or '—'} &nbsp;|&nbsp;
                <b>{T['lbl_date']}:</b> {date_val or '—'} &nbsp;|&nbsp;
                <b>{T['lbl_type']}:</b> {type_val or '—'} <br/>
                <b>{T['lbl_link']}:</b> <a href="{link_val}" target="_blank">{link_val}</a>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# 11. БЎЛИМ 1: Қидирув (Кирилл/Лотин + имло хатоси + ISSN)
if selected_tab == T["tabs"][0]:
    st.subheader(T["search_title"])
    query = st.text_input(
        "search_input",
        placeholder=T["search_placeholder"],
        label_visibility="collapsed",
    )

    if not query.strip():
        st.info(T["search_hint"])
    elif df.empty:
        st.error(f"База файли ({DATA_FILE}) топилмади.")
    else:
        q_norm = normalize_text(query)
        q_issn = normalize_issn(query)
        is_issn_query = (len(q_issn) >= 4 and q_issn.isdigit()) or (len(q_issn) == 8)

        results = []
        for idx, row in df.iterrows():
            score = 0.0
            if col_map["issn"] and q_issn:
                row_issn = normalize_issn(row.get(col_map["issn"], ""))
                if q_issn and row_issn and q_issn in row_issn:
                    score = 1.0
            if score < 1.0:
                name_norm = normalize_text(row.get(col_map["name"], ""))
                s = fuzzy_match(q_norm, name_norm)
                if s > score:
                    score = s
            if (is_issn_query and score == 1.0) or (not is_issn_query and score >= 0.65):
                results.append((score, row))

        results.sort(key=lambda x: x[0], reverse=True)

        if not results:
            st.warning(T["not_found"])
        else:
            st.success(T["found_count"].format(n=len(results)))
            for _, row in results[:20]:
                render_journal_card(row, T, col_map)

# 12. БЎЛИМ 2: Мавзу ва шифр бўйича танлаш
elif selected_tab == T["tabs"][1]:
    st.subheader(T["filter_title"])
    if df.empty:
        st.error(f"База файли ({DATA_FILE}) топилмади.")
    else:
        fc1, fc2 = st.columns([1, 2])
        with fc1:
            code_options = [T["all_codes"]] + available_codes
            selected_code = st.selectbox(T["filter_code"], options=code_options, index=0)
        with fc2:
            topic_query = st.text_input(
                T["filter_topic"],
                value="",
                placeholder=T["filter_topic_ph"],
            )

        filtered = df.copy()

        # 1) Шифр бўйича саралаш
        if selected_code != T["all_codes"]:
            pure_code = selected_code.split("—")[0].strip()
            code_hits = []
            for idx, row in filtered.iterrows():
                row_all_text = " ".join(str(v) for v in row.values)
                if pure_code in row_all_text:
                    code_hits.append(idx)
            if code_hits:
                filtered = filtered.loc[code_hits]
            else:
                spec_name = selected_code.split("—")[1].strip() if "—" in selected_code else ""
                if spec_name:
                    spec_norm = normalize_text(spec_name)
                    s_words = [w for w in spec_norm.split() if len(w) >= 4]
                    name_hits = [
                        idx for idx, row in filtered.iterrows()
                        if any(w in normalize_text(str(row.get(col_map["name"], ""))) for w in s_words)
                    ]
                    if name_hits:
                        filtered = filtered.loc[name_hits]

        # 2) Мақола номи ёки мавзу бўйича саралаш
        if topic_query.strip():
            tq_norm = normalize_text(topic_query)
            t_words = [w for w in tq_norm.split() if len(w) >= 3]
            matched_rows = []
            for idx, row in filtered.iterrows():
                row_text = normalize_text(
                    f"{row.get(col_map['name'], '')} {row.get(col_map['code'], '')} {row.get(col_map['type'], '')}"
                )
                score = 0.0
                if tq_norm in row_text:
                    score = 1.0
                elif t_words:
                    hits = sum(1 for w in t_words if w in row_text or fuzzy_match(w, row_text) >= 0.75)
                    if hits > 0:
                        score = hits / len(t_words)
                if score > 0:
                    matched_rows.append((score, idx))

            matched_rows.sort(key=lambda x: x[0], reverse=True)
            filtered = filtered.loc[[idx for _, idx in matched_rows]] if matched_rows else filtered.iloc[0:0]

        if filtered.empty:
            st.warning(T["no_match"])
        else:
            st.success(T["found_count"].format(n=len(filtered)))
            for _, row in filtered.head(30).iterrows():
                render_journal_card(row, T, col_map)

# 13. БЎЛИМ 3: AI Ассистент ва таҳлил
elif selected_tab == T["tabs"][2]:
    st.subheader(T["ai_title"])
    user_prompt = st.text_area("ai_input", placeholder=T["ai_placeholder"], height=120, label_visibility="collapsed")
    if st.button(T["ai_btn"], type="primary"):
        if user_prompt.strip():
            with st.spinner(T["ai_thinking"]):
                try:
                    messages = [HumanMessage(content=user_prompt)]
                    response = llm_with_tools.invoke(messages)
                    if getattr(response, "tool_calls", None):
                        messages.append(response)
                        for tc in response.tool_calls:
                            tool_fn = tools_map.get(tc["name"])
                            if tool_fn:
                                tool_res = tool_fn.invoke(tc["args"])
                                messages.append(ToolMessage(content=str(tool_res), tool_call_id=tc["id"]))
                        final_resp = llm_with_tools.invoke(messages)
                        st.markdown(clean_text(final_resp.content))
                    else:
                        st.markdown(clean_text(response.content))
                except Exception as e:
                    st.error(f"Хатолик юз берди: {e}")