import streamlit as st
from my_agent import llm_with_tools, tools_map, clean_text
from langchain_core.messages import HumanMessage, ToolMessage

st.set_page_config(page_title="Менинг AI Агентим", page_icon="🤖")
st.title("🤖 Менинг AI Агентим")
st.caption("Интернетдан қидира олади ва математик ҳисоб-китоб қилади")

# Чат тарихини сақлаш
if "messages" not in st.session_state:
    st.session_state.messages = []

# Олдинги хабарларни кўрсатиш
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Янги савол киритиш ойнаси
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