import io
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


def make_boxplot_bytes(df: pd.DataFrame, group_col: str, value_col: str) -> bytes:
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    sns.boxplot(data=df, x=group_col, y=value_col, ax=ax, palette="Set2")
    sns.stripplot(data=df, x=group_col, y=value_col, ax=ax, color="black", alpha=0.35, size=3.5)
    ax.set_title(f"{value_col} — {group_col}", fontsize=12, fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180)
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()