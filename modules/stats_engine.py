import numpy as np
import pandas as pd
from scipy import stats


def check_normality(series: pd.Series):
    """Нормал тақсимотни автоматик текшириш."""
    s = pd.to_numeric(series, errors="coerce").dropna()
    n = len(s)
    if n < 3:
        return False, np.nan, "—", n
    if n < 50:
        stat, p = stats.shapiro(s)
        method = "Shapiro-Wilk"
    else:
        s_std = (s - s.mean()) / (s.std(ddof=1) + 1e-12)
        stat, p = stats.kstest(s_std, "norm")
        method = "Kolmogorov-Smirnov"
    return bool(p >= 0.05), float(p), method, n


def format_p(p: float) -> str:
    if pd.isna(p):
        return "—"
    if p < 0.001:
        return "< 0.001*"
    return f"{p:.3f}" + ("*" if p < 0.05 else "")


def descriptive_numeric(series: pd.Series) -> dict:
    s = pd.to_numeric(series, errors="coerce").dropna()
    is_norm, p_norm, norm_test, n = check_normality(s)
    mean_v = float(s.mean()) if n else np.nan
    sd_v = float(s.std(ddof=1)) if n > 1 else np.nan
    med_v = float(s.median()) if n else np.nan
    q1 = float(s.quantile(0.25)) if n else np.nan
    q3 = float(s.quantile(0.75)) if n else np.nan
    ci_low, ci_high = (np.nan, np.nan)
    if n > 1 and sd_v > 0:
        ci_low, ci_high = stats.t.interval(0.95, n - 1, loc=mean_v, scale=sd_v / np.sqrt(n))

    summary = (
        f"{mean_v:.2f} ± {sd_v:.2f}"
        if is_norm
        else f"{med_v:.2f} [{q1:.2f}; {q3:.2f}]"
    )
    return {
        "n": n,
        "is_normal": is_norm,
        "norm_test": norm_test,
        "p_norm": p_norm,
        "mean_sd": f"{mean_v:.2f} ± {sd_v:.2f}" if n else "—",
        "ci_95": f"[{ci_low:.2f}; {ci_high:.2f}]" if not pd.isna(ci_low) else "—",
        "median_iqr": f"{med_v:.2f} [{q1:.2f}; {q3:.2f}]" if n else "—",
        "min_max": f"{s.min():.2f} – {s.max():.2f}" if n else "—",
        "auto_summary": summary,
    }


def descriptive_categorical(series: pd.Series) -> pd.DataFrame:
    s = series.dropna().astype(str)
    total = len(s)
    counts = s.value_counts()
    rows = []
    for cat, cnt in counts.items():
        pct = (cnt / total * 100) if total else 0.0
        rows.append({"Category": cat, "n": int(cnt), "%": round(pct, 1), "n (%)": f"{cnt} ({pct:.1f}%)"})
    return pd.DataFrame(rows)


def compare_numeric_by_group(df: pd.DataFrame, group_col: str, value_col: str) -> dict:
    sub = df[[group_col, value_col]].copy()
    sub[value_col] = pd.to_numeric(sub[value_col], errors="coerce")
    sub = sub.dropna()

    groups = [g[value_col].values for _, g in sub.groupby(group_col) if len(g) > 0]
    group_names = [str(name) for name, g in sub.groupby(group_col) if len(g) > 0]
    k = len(groups)

    if k < 2:
        return {"error": "Таққослаш учун камида 2 та гуруҳ керак."}

    norm_flags = [check_normality(pd.Series(g))[0] for g in groups]
    all_normal = all(norm_flags)

    if k == 2:
        if all_normal:
            _, p_lev = stats.levene(groups[0], groups[1])
            if p_lev >= 0.05:
                stat, p_val = stats.ttest_ind(groups[0], groups[1], equal_var=True)
                method = "Student's t-test"
            else:
                stat, p_val = stats.ttest_ind(groups[0], groups[1], equal_var=False)
                method = "Welch's t-test"
        else:
            stat, p_val = stats.mannwhitneyu(groups[0], groups[1], alternative="two-sided")
            method = "Mann–Whitney U-test"
    else:
        if all_normal:
            stat, p_val = stats.f_oneway(*groups)
            method = "One-way ANOVA"
        else:
            stat, p_val = stats.kruskal(*groups)
            method = "Kruskal–Wallis H-test"

    group_stats = {}
    for name, vals in zip(group_names, groups):
        d = descriptive_numeric(pd.Series(vals))
        group_stats[name] = d["mean_sd"] if all_normal else d["median_iqr"]

    return {
        "variable": value_col,
        "method": method,
        "statistic": round(float(stat), 3),
        "p_value": float(p_val),
        "p_formatted": format_p(float(p_val)),
        "significant": bool(p_val < 0.05),
        "all_normal": all_normal,
        "group_stats": group_stats,
    }


def compare_categorical_by_group(df: pd.DataFrame, group_col: str, cat_col: str) -> dict:
    ct = pd.crosstab(df[group_col].astype(str), df[cat_col].astype(str))
    if ct.shape[0] < 2 or ct.shape[1] < 2:
        return {"error": "Жадвал камида 2×2 бўлиши керак."}

    chi2, p_chi, dof, expected = stats.chi2_contingency(ct)
    min_exp = float(expected.min())

    if ct.shape == (2, 2) and min_exp < 5:
        _, p_val = stats.fisher_exact(ct)
        method = "Fisher's exact test"
        stat_val = np.nan
    else:
        p_val = p_chi
        method = "Pearson χ² test"
        stat_val = chi2

    return {
        "variable": cat_col,
        "method": method,
        "statistic": None if pd.isna(stat_val) else round(float(stat_val), 3),
        "p_value": float(p_val),
        "p_formatted": format_p(float(p_val)),
        "significant": bool(p_val < 0.05),
        "crosstab": ct,
    }