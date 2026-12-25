import numpy as np
import pandas as pd
import streamlit as st
from modules.charts import make_boxplot_bytes
from modules.data_loader import detect_variable_types, load_table
from modules.i18n import TEXTS
from modules.report_docx import build_docx_report
from modules.stats_engine import (
    compare_categorical_by_group,
    compare_numeric_by_group,
    descriptive_categorical,
    descriptive_numeric,
)

st.set_page_config(
    page_title="MedStat — Тиббий Статистика",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Замонавий CSS дизайн
st.markdown(
    """
    <style>
    .hero-card {
        background: linear-gradient(135deg, #0369A1 0%, #0284C7 55%, #0D9488 100%);
        padding: 1.6rem 2rem;
        border-radius: 16px;
        color: white;
        margin-bottom: 1.2rem;
        box-shadow: 0 8px 24px rgba(2, 132, 199, 0.18);
    }
    .hero-card h1 {
        color: white;
        margin: 0;
        font-size: 2rem;
        font-weight: 700;
    }
    .hero-card p {
        color: #E0F2FE;
        margin: 0.4rem 0 0 0;
        font-size: 1rem;
    }
    .step-box {
        background: white;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 1rem 1.2rem;
        text-align: center;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
    }
    .step-box h4 {
        margin: 0.2rem 0;
        color: #0369A1;
    }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .stDeployButton {display: none;}
    </style>
    """,
    unsafe_allow_html=True,
)


def make_demo_data() -> pd.DataFrame:
    """Синаш учун тайёр тиббий жадвал (Асосий ва Назорат гуруҳлари)."""
    rng = np.random.default_rng(42)
    n = 80
    groups = ["Асосий гуруҳ"] * (n // 2) + ["Назорат гуруҳи"] * (n // 2)
    sex = rng.choice(["Эркак", "Аёл"], size=n)
    age = np.concatenate([rng.normal(48, 9, n // 2), rng.normal(45, 8, n // 2)]).round(0)
    glucose = np.concatenate([rng.normal(7.4, 1.3, n // 2), rng.normal(5.3, 0.7, n // 2)]).round(2)
    bmi = np.concatenate([rng.normal(28.5, 3.8, n // 2), rng.normal(24.1, 2.9, n // 2)]).round(1)
    complication = np.concatenate(
        [
            rng.choice(["Бор", "Йўқ"], size=n // 2, p=[0.45, 0.55]),
            rng.choice(["Бор", "Йўқ"], size=n // 2, p=[0.15, 0.85]),
        ]
    )
    return pd.DataFrame(
        {
            "Гуруҳ": groups,
            "Жинси": sex,
            "Ёши": age,
            "ТВИ (BMI)": bmi,
            "Глюкоза (mmol/L)": glucose,
            "Асорат": complication,
        }
    )


# Ён панель (Sidebar)
with st.sidebar:
    st.markdown("### 🧬 MedStat AI")
    lang = st.selectbox(
        "🌐 Тил / Язык / Language",
        list(TEXTS.keys()),
        format_func=lambda k: TEXTS[k]["name"],
        index=0,
    )
    T = TEXTS[lang]
    st.divider()
    st.markdown("#### 📂 Маълумот юклаш")
    uploaded = st.file_uploader(T["upload"], type=["xlsx", "csv"], label_visibility="collapsed")
    use_demo = st.button("✨ Демо маълумот билан синаш", use_container_width=True, type="secondary")

# Чиройли Hero баннер
st.markdown(
    f"""
    <div class="hero-card">
        <h1>{T["title"]}</h1>
        <p>{T["subtitle"]}</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Демо маълумотни сессияда сақлаш
if use_demo:
    st.session_state["demo_df"] = make_demo_data()
if uploaded is not None:
    st.session_state.pop("demo_df", None)

df = None
if uploaded is not None:
    df = load_table(uploaded)
elif "demo_df" in st.session_state:
    df = st.session_state["demo_df"]

# Агар файл юкланмаган бўлса — фойдаланувчига 3 қадамли қулай йўриқнома
if df is None:
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            '<div class="step-box"><h2>1️⃣</h2><h4>Файл юкланг</h4><p>Excel (.xlsx) ёки CSV жадвалингизни чап панелга юкланг</p></div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            '<div class="step-box"><h2>2️⃣</h2><h4>Автоматик таҳлил</h4><p>Нормаллик, Student/Mann-Whitney, χ² ва графиклар автоматик ҳисобланади</p></div>',
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            '<div class="step-box"><h2>3️⃣</h2><h4>Word ҳисобот</h4><p>Диссертация ва мақолага тайёр .docx жадвал ва графикларни юклаб олинг</p></div>',
            unsafe_allow_html=True,
        )
    st.info("💡 Ҳозирча тайёр Excel файлингиз бўлмаса, чап панелдаги **«✨ Демо маълумот билан синаш»** тугмасини босиб кўринг.")
    st.stop()

num_cols, cat_cols = detect_variable_types(df)
missing_pct = round(float(df.isna().sum().sum()) / max(df.size, 1) * 100, 1)

# KPI карточкалар
k1, k2, k3, k4 = st.columns(4)
k1.metric("👥 Кузатувлар (қатор)", len(df))
k2.metric("🔢 Миқдорий белгилар", len(num_cols))
k3.metric("🏷️ Сифат белгилари", len(cat_cols))
k4.metric("⚠️ Бўш катакчалар", f"{missing_pct}%")

with st.expander(T["preview"]):
    st.dataframe(df.head(15), use_container_width=True)

tab1, tab2, tab3 = st.tabs(T["tabs"])

# 1. Тавсифий статистика
desc_rows = []
for col in num_cols:
    d = descriptive_numeric(df[col])
    desc_rows.append(
        {
            "Variable": col,
            "n": d["n"],
            "Distribution": T["normal"] if d["is_normal"] else T["non_normal"],
            "Test": d["norm_test"],
            "M ± SD": d["mean_sd"],
            "Me [Q1; Q3]": d["median_iqr"],
            "95% CI": d["ci_95"],
            "Min – Max": d["min_max"],
        }
    )
desc_df = pd.DataFrame(desc_rows)

with tab1:
    if not desc_df.empty:
        st.dataframe(desc_df, use_container_width=True, hide_index=True)
    for col in cat_cols:
        with st.expander(f"📋 {col}"):
            st.dataframe(descriptive_categorical(df[col]), use_container_width=True, hide_index=True)

# 2. Гуруҳларни таққослаш
comparison_results = []
with tab2:
    if not cat_cols:
        st.warning("Гуруҳлаш учун сифат (категориал) устун топилмади.")
    else:
        col_g1, col_g2 = st.columns([1, 2])
        with col_g1:
            group_col = st.selectbox(T["group_col"], options=cat_cols)
        target_options = [c for c in df.columns if c != group_col]
        with col_g2:
            selected_targets = st.multiselect(T["target_cols"], options=target_options, default=target_options[:3])

        for col in selected_targets:
            st.markdown(f"#### 🔹 {col}")
            if col in num_cols:
                res = compare_numeric_by_group(df, group_col, col)
                if "error" in res:
                    st.warning(res["error"])
                    continue
                chart_bytes = make_boxplot_bytes(df, group_col, col)
                res["chart_bytes"] = chart_bytes
                comparison_results.append(res)

                c1, c2 = st.columns([1.2, 1])
                with c1:
                    st.write(f"**Усул:** `{res['method']}` | **p = `{res['p_formatted']}`**")
                    st.success(T["sig"]) if res["significant"] else st.info(T["nsig"])
                    st.dataframe(
                        pd.DataFrame(res["group_stats"].items(), columns=[group_col, "Кўрсаткич"]),
                        use_container_width=True,
                        hide_index=True,
                    )
                with c2:
                    st.image(chart_bytes, use_container_width=True)
            else:
                res = compare_categorical_by_group(df, group_col, col)
                if "error" in res:
                    st.warning(res["error"])
                    continue
                comparison_results.append(res)
                st.write(f"**Усул:** `{res['method']}` | **p = `{res['p_formatted']}`**")
                st.success(T["sig"]) if res["significant"] else st.info(T["nsig"])
                st.dataframe(res["crosstab"], use_container_width=True)
            st.divider()

# 3. Word ҳисобот экспорт
with tab3:
    st.markdown("### 📄 Диссертация ва мақола учун тайёр ҳисобот")
    st.write("Қуйидаги тугмани босиб, барча жадваллар, `p`-қийматлар ва Boxplot графиклари жамланган Word (`.docx`) файлини юклаб олинг.")
    docx_bytes = build_docx_report(T["title"], desc_df, comparison_results, lang=lang)
    st.download_button(
        label=T["download_btn"],
        data=docx_bytes,
        file_name="MedStat_Report.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        type="primary",
    )