import pandas as pd


def load_table(uploaded_file) -> pd.DataFrame:
    """Excel (.xlsx) ёки CSV файлини DataFrame кўринишида юклаш."""
    name = uploaded_file.name.lower()
    if name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file)
    # Устун номларидаги ортиқча бўш жойларни тозалаш
    df.columns = [str(c).strip() for c in df.columns]
    return df


def detect_variable_types(df: pd.DataFrame):
    """Устунларни миқдорий (numeric) ва сифат (categorical) турларга ажратиш."""
    num_cols = []
    cat_cols = []

    for col in df.columns:
        s = df[col].dropna()
        if s.empty:
            continue
        if pd.api.types.is_numeric_dtype(s):
            # Агар ноёб қийматлар сони кам бўлса (масалан 0/1 ёки 1/2/3), сифат белгиси сифатида олинади
            if s.nunique() <= 5 and len(s) >= 15:
                cat_cols.append(col)
            else:
                num_cols.append(col)
        else:
            cat_cols.append(col)

    return num_cols, cat_cols