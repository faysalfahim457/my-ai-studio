import streamlit as st
from openai import OpenAI
import os
import base64

# ১. ফাস্ট লোডিং পেজ কনফিগারেশন
st.set_page_config(
    page_title="AI Studio",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ক্লিন গুগল এআই স্টুডিও স্টাইল CSS
st.markdown("""
    <style>
    .block-container {padding-top: 1rem; padding-bottom: 6rem;}
    .stChatInput {bottom: 10px;}
    .user-img-card {border-radius: 8px; margin-bottom: 8px;}
    </style>
""", unsafe_allow_html=True)

# ২. ওপেনরাউটার ক্লায়েন্ট ক্যাশ (ইনস্ট্যান্ট লোডের জন্য)
@st.cache_resource
def get_client(key):
    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=key,
        default_headers={"HTTP-Referer": "https://render.com"}
    )

api_key = os.environ.get("OPENROUTER_API_KEY")
if not api_key:
    st.error("OPENROUTER_API_KEY পাওয়া যায়নি! Render সেটিংসে এটি যোগ করুন।")
    st.stop()

client = get_client(api_key)

# ৩. সাইডবার (মডেল পরিচিতি ও হিস্ট্রি)
with st.sidebar:
    st.markdown("### 🤖 অ্যাক্টিভ মডেল")
    st.success("Qwen (কুয়েন) - ফুলস্ট্যাক ও ডিজাইন এআই")
    st.divider()
    
    if st.button("🗑️ নতুন চ্যাট শুরু করুন", use_container_width=True):
        st.session_state.messages = []
        st.session_state.history_titles = []
        st.rerun()

    st.markdown("### 📜 সাম্প্রতিক প্রশ্নসমূহ")
    if "history_titles" in st.session_state and st.session_state.history_titles:
        for idx, title in enumerate(st.session_state.history_titles[-8:], 1):
            st.caption(f"{idx}. {title[:30]}...")
    else:
        st.caption("এখনো কোনো চ্যাট হিস্ট্রি নেই।")

# ৪. সেশন স্টেট ইনিশিয়ালাইজেশন
if "messages" not in st.session_state:
    st.session_state.messages = []

if "history_titles" not in st.session_state:
    st.session_state.history_titles = []

if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0

# ৫. চ্যাট হিস্ট্রি ডিসপ্লে (ইউজারের ছবির থাম্বনেইল সহ)
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            # ইউজার কোনো ছবি পাঠিয়ে থাকলে তা মেসেজের ভেতরে দেখানো
            if "image_bytes" in msg and msg["image_bytes"]:
                st.image(msg["image_bytes"], width=200, caption="সংযুক্ত স্ক্রিনশট")
            st.markdown(msg["content"])
        else:
            # এআই রেসপন্স ও কপি অপশন
            st.markdown(msg["content"])
            st.code(msg["content"], language="markdown")

# ৬. নিচে গুগল এআই স্টুডিওর মতো ছবি আপলোড বক্স
with st.container():
    uploaded_file = st.file_uploader(
        "ছবি আপলোড করুন",
        type=["png", "jpg", "jpeg"],
        key=f"file_up_{st.session_state.uploader_key}",
        label_visibility="collapsed"
    )
    # ছবি সিলেক্ট করা থাকলে নিচে ছোট প্রিভিউ দেখাবে
    if uploaded_file:
        st.image(uploaded_file, width=120, caption="সংযুক্ত হয়েছে (মেসেজ পাঠালে সাথে যাবে)")

# ৭. ইউজার ইনপুট ও প্রসেসিং
if prompt := st.chat_input("এখানে লিখুন..."):
    # মেসেজ হিস্ট্রিতে ডাটা সাজানো
    img_data = uploaded_file.getvalue() if uploaded_file else None
    img_type = uploaded_file.type if uploaded_file else None

    # চ্যাট লিস্টে সংরক্ষণ
    st.session_state.history_titles.append(prompt)
    st.session_state.messages.append({
        "role": "user",
        "content": prompt,
        "image_bytes": img_data
    })

    # স্ক্রিনে ইউজারের মেসেজ ও ছবি দেখানো
    with st.chat_message("user"):
        if img_data:
            st.image(img_data, width=200, caption="সংযুক্ত স্ক্রিনশট")
        st.markdown(prompt)

    # এআই-এর কাছে রিকোয়েস্ট তৈরি
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""

        api_messages = [
            {
                "role": "system",
                "content": (
                    "You are Qwen, a world-class coding and UI/UX expert. "
                    "Write complete, production-ready, beautiful code. "
                    "If an image or website screenshot is provided, clone its layout, colors, buttons, and design pixel-by-pixel. "
                    "Never omit or shorten code."
                )
            }
        ]

        # পূর্বের কথোপকথন
        for m in st.session_state.messages[:-1]:
            api_messages.append({"role": m["role"], "content": m["content"]})

        # বর্তমান প্রম্পট (ছবি থাকলে বেস৬৪ এনকোড করে পাঠানো)
        user_content = [{"type": "text", "text": prompt}]
        if img_data:
            b64_img = base64.b64encode(img_data).decode("utf-8")
            user_content.append({
                "type": "image_url",
                "image_url": {"url": f"data:{img_type};base64,{b64_img}"}
            })

        api_messages.append({"role": "user", "content": user_content})

        try:
            # স্বয়ংক্রিয় ওপেনরাউটার ফ্রি ইঞ্জিন
            response = client.chat.completions.create(
                model="openrouter/free",
                messages=api_messages,
                stream=True
            )

            for chunk in response:
                content = chunk.choices[0].delta.content or ""
                full_response += content
                message_placeholder.markdown(full_response + "▌")

            message_placeholder.markdown(full_response)
            st.code(full_response, language="markdown")

        except Exception as e:
            full_response = f"সার্ভার এরর: {str(e)}"
            message_placeholder.error(full_response)

    st.session_state.messages.append({"role": "assistant", "content": full_response})

    # মেসেজ পাঠানোর পর আপলোড বক্সটি স্বয়ংক্রিয়ভাবে ক্লিয়ার করে দেওয়া
    if uploaded_file:
        st.session_state.uploader_key += 1
        st.rerun()
