import streamlit as st
from openai import OpenAI
import os
import base64

# ১. পেজ কনফিগারেশন ও সুপারফাস্ট লোডিং
st.set_page_config(
    page_title="Qwen AI Studio",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ২. কাস্টম CSS (দ্রুত লোড ও ক্লিন লুকের জন্য)
st.markdown("""
    <style>
    .block-container {padding-top: 1.5rem; padding-bottom: 5rem;}
    .stChatInput {bottom: 15px;}
    .css-1d391kg {padding-top: 1rem;}
    </style>
""", unsafe_allow_html=True)

# ৩. ক্লায়েন্ট ক্যাশিং (যাতে প্রতিবার পেজ রিলোড নিতে সময় না নেয়)
@st.cache_resource
def get_ai_client(api_key):
    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
        default_headers={
            "HTTP-Referer": "https://render.com",
            "X-Title": "Qwen AI Studio",
        }
    )

api_key = os.environ.get("OPENROUTER_API_KEY")
if not api_key:
    st.error("⚠️ OPENROUTER_API_KEY পাওয়া যায়নি! Render সেটিংসে এটি যোগ করুন।")
    st.stop()

client = get_ai_client(api_key)

# ৪. সাইডবার (মডেল পরিচিতি ও চ্যাট হিস্ট্রি)
with st.sidebar:
    st.title("🤖 মডেল কন্ট্রোল")
    st.success("🟢 সক্রিয় মডেল: **Qwen (কুয়েন)**")
    st.caption("কোডিং, ওয়েব ডিজাইন ও লজিকের জন্য ডেডিকেটেড এআই।")
    
    st.divider()
    
    # নতুন চ্যাট শুরু করার বাটন
    if st.button("🗑️ নতুন চ্যাট শুরু করুন", use_container_width=True):
        st.session_state.messages = []
        st.session_state.history_titles = []
        st.rerun()

    # পূর্বের মেসেজের হিস্ট্রি লিস্ট
    st.subheader("📜 পূর্বের হিস্ট্রি")
    if "history_titles" not in st.session_state or not st.session_state.history_titles:
        st.caption("এখনো কোনো হিস্ট্রি নেই।")
    else:
        for idx, title in enumerate(st.session_state.history_titles[-10:], 1):
            st.text(f"{idx}. {title[:28]}...")

# ৫. চ্যাট মেমোরি স্টেট
if "messages" not in st.session_state:
    st.session_state.messages = []

if "history_titles" not in st.session_state:
    st.session_state.history_titles = []

# ৬. মেসেজ প্রদর্শন (কপি ও হাইড অপশন সহ)
for i, message in enumerate(st.session_state.messages):
    with st.chat_message(message["role"]):
        # ইউজারের মেসেজ
        if message["role"] == "user":
            st.markdown(message["content"])
        # এআই-এর মেসেজ (হাইড এবং কপি ফিচার সহ)
        else:
            with st.expander("👁️ মেসেজ হাইড / শো করুন", expanded=True):
                st.markdown(message["content"])
                # সহজে এক ক্লিকে সম্পূর্ণ কোড/টেক্সট কপি করার বক্স
                st.code(message["content"], language="markdown")

# ৭. ছবি আপলোড বার (ইনপুটের ঠিক ওপরে কমপ্যাক্ট আকারে)
with st.container():
    uploaded_file = st.file_uploader(
        "📎 ছবি/স্ক্রিনশট আপলোড করুন (প্রয়োজনে):", 
        type=["png", "jpg", "jpeg"],
        label_visibility="collapsed"
    )

# ৮. ইউজার ইনপুট (লেখা থাকবে: "এখানে লিখুন...")
if prompt := st.chat_input("এখানে লিখুন..."):
    # হিস্ট্রিতে যোগ করা
    st.session_state.history_titles.append(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""

        # সিস্টেম প্রম্পট (যাতে নির্ভুল ও পূর্ণাঙ্গ কোড দেয়)
        api_messages = [
            {
                "role": "system",
                "content": (
                    "You are Qwen, an expert full-stack developer, UI/UX architect, and coding assistant. "
                    "Write full, production-ready, modern code (HTML, Tailwind CSS, JavaScript, etc.). "
                    "Never omit or shorten code. Answer directly, clearly, and helpfully."
                )
            }
        ]

        # পুরনো চ্যাট হিস্ট্রি
        for msg in st.session_state.messages[:-1]:
            api_messages.append({"role": msg["role"], "content": msg["content"]})

        # বর্তমান প্রম্পট (ছবি থাকলে ছবি যুক্ত হবে)
        user_content = [{"type": "text", "text": prompt}]
        if uploaded_file:
            img_b64 = base64.b64encode(uploaded_file.getvalue()).decode("utf-8")
            user_content.append({
                "type": "image_url",
                "image_url": {"url": f"data:{uploaded_file.type};base64,{img_b64}"}
            })

        api_messages.append({"role": "user", "content": user_content})

        # ব্যাকএন্ড কল (ব্যর্থ হলে স্বয়ংক্রিয় ব্যাকআপ মডেল চালাবে যাতে এরর না আসে)
        try:
            try:
                # প্রাথমিক ফ্রি Qwen মডেল
                response = client.chat.completions.create(
                    model="openrouter/free", # স্বয়ংক্রিয়ভাবে ১০০% ফ্রি কিউয়েন বা সমমানের মডেল লোড করে
                    messages=api_messages,
                    stream=True
                )
            except Exception:
                # অল্টারনেটিভ ফ্রি মডেল
                response = client.chat.completions.create(
                    model="meta-llama/llama-3.3-70b-instruct:free",
                    messages=api_messages,
                    stream=True
                )

            for chunk in response:
                content = chunk.choices[0].delta.content or ""
                full_response += content
                message_placeholder.markdown(full_response + "▌")

            message_placeholder.markdown(full_response)

        except Exception as e:
            full_response = f"সার্ভার এরর: {str(e)}"
            message_placeholder.error(full_response)

    st.session_state.messages.append({"role": "assistant", "content": full_response})
