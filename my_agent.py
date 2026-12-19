import os
from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_community.tools import DuckDuckGoSearchRun

# 1. API калитни юклаш
load_dotenv()

# 2. Биринчи восита: кўпайтириш
@tool
def multiply(a: int, b: int) -> int:
    """Иккита бутун сонни кўпайтириш учун восита."""
    return a * b

# 3. Иккинчи восита: интернетдан қидириш (ҳимояланган)
search = DuckDuckGoSearchRun()

@tool
def search_internet(query: str) -> str:
    """Интернетдан янги ёки аниқ маълумотларни қидириш учун восита."""
    try:
        return search.invoke(query)
    except Exception as e:
        return f"Интернетдан қидиришда хатолик юз берди ({e}). Илтимос, саволга ўз билимингиздан келиб чиқиб жавоб беринг."

# Барча воситалар рўйхати
tools = [multiply, search_internet]
tools_map = {t.name: t for t in tools}

# 4. Агентнинг мияси (Gemini) ва воситаларни боғлаш
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    google_api_key=os.getenv("GEMINI_API_KEY")
)
llm_with_tools = llm.bind_tools(tools)

# Жавобни тоза матн қилиб чиқариш учун ёрдамчи функция
def clean_text(content):
    if isinstance(content, list):
        return "".join(item.get("text", "") for item in content if isinstance(item, dict))
    return str(content)