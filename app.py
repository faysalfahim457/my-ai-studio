import streamlit as st
from openai import OpenAI
import os
import base64

# ১. পেজ সেটআপ ও ফাস্ট লোডিং
st.set_page_config(
    page_title="AI Studio",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# গুগল এআই স্টুডিও স্টাইল CSS
st.markdown("""
    <style>
    .block-container {padding-top: 1rem; padding-bottom: 5rem;}
    [data-testid="stChatMessage"] {padding: 0.8rem 1rem;}
    /* কোড ব্লকের কপি বাটন সুন্দর দেখানো */
    .stCodeBlock {border-radius: 8px;}
    </style>
""", unsafe_allow_html=True)

# ২. ওপেনরাউটার ক্লায়েন্ট
@st.cache_resource
def get_client(key):
    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=key,
        default_headers={"HTTP-Referer": "https://render.com"}
    )

api_key = os.environ.get("OPENROUTER_API_KEY")
if not api_key:
    st.error("⚠️ OPENROUTER_API_KEY পাওয়া যায়নি! Render Environment Variables চেক করুন।")
    st.stop()

client = get_client(api_key)

# ৩. সাইডবার (মডেল পরিচিতি ও হিস্ট্রি)
with st.sidebar:
    st.markdown("### 🤖 অ্যাক্টিভ মডেল")
    st.success("Qwen (কুয়েন) - ফুলস্ট্যাক ও ডিজাইন এআই")
    st.caption("কোডিং, ওয়েব ডিজাইন ও পিক্সেল-পারফেক্ট ক্লোনিং।")
    st.divider()
    
    if st.button("🗑️ নতুন চ্যাট শুরু করুন", use_container_width=True):
        st.session_state.messages = []
        st.session_state.history_titles = []
        st.rerun()

    st.markdown("### 📜 সাম্প্রতিক প্রশ্নসমূহ")
    if "history_titles" in st.session_state and st.session_state.history_titles:
        for idx, title in enumerate(st.session_state.history_titles[-10:], 1):
            st.caption(f"{idx}. {title[:28]}...")
    else:
        st.caption("কোনো হিস্ট্রি নেই।")

# ৪. সেশন স্টেট
if "messages" not in st.session_state:
    st.session_state.messages = []

if "history_titles" not in st.session_state:
    st.session_state.history_titles = []

# ৫. চ্যাট হিস্ট্রি প্রদর্শন (মাত্র একবার আসবে এবং কোডে কপি বাটন থাকবে)
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            if msg.get("image_bytes"):
                st.image(msg["image_bytes"], width=220, caption="সংযুক্ত স্ক্রিনশট")
            if msg.get("content"):
                st.markdown(msg["content"])
        else:
            # এআই রেসপন্স মাত্র একবার রেন্ডার হবে (কোড ব্লকে অটো কপি বাটন থাকে)
            st.markdown(msg["content"])

# ৬. ইনপুট বক্সের ভেতরেই ফাইল আপলোড অপশন
prompt_data = st.chat_input(
    placeholder="এখানে লিখুন...",
    accept_file=True,
    file_type=["png", "jpg", "jpeg"]
)

# ৭. ইউজার মেসেজ পাঠালে
if prompt_data:
    user_text = prompt_data.text if hasattr(prompt_data, "text") else str(prompt_data)
    files = prompt_data.files if hasattr(prompt_data, "files") else []
    
    img_data = None
    img_type = None
    if files:
        img_data = files[0].getvalue()
        img_type = files[0].type

    display_title = user_text if user_text else "সংযুক্ত স্ক্রিনশট"
    st.session_state.history_titles.append(display_title)

    # ইউজারের চ্যাটে সংরক্ষণ
    st.session_state.messages.append({
        "role": "user",
        "content": user_text,
        "image_bytes": img_data
    })

    # স্ক্রিনে ইউজারের মেসেজ ও ছবি দেখানো
    with st.chat_message("user"):
        if img_data:
            st.image(img_data, width=220, caption="সংযুক্ত স্ক্রিনশট")
        if user_text:
            st.markdown(user_text)

    # এআই-এর প্রসেসিং
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""

        # সিস্টেম প্রম্পট (গুগল এআই স্টুডিও স্টাইলে কোড ফাইল সাজিয়ে দেওয়ার জন্য)
        api_messages = [
            {
                "role": "system",
                "content": (
                    "You are Qwen, an expert full-stack developer and UI/UX engineer. "
                    "Always organize code files cleanly like Google AI Studio. "
                    "For each file, clearly write the file name (e.g., '### 1. index.html') and place the code inside standard markdown code blocks (e.g., ```html ... ```). "
                    "Never omit or truncate code. Provide complete, ready-to-run files with modern design."
                )
            }
        ]

        # পূর্বের কথোপকথন
        for m in st.session_state.messages[:-1]:
            if m.get("content"):
                api_messages.append({"role": m["role"], "content": m["content"]})

        # বর্তমান প্রম্পট
        user_content = []
        if user_text:
            user_content.append({"type": "text", "text": user_text})
        if img_data:
            b64_img = base64.b64encode(img_data).decode("utf-8")
            user_content.append({
                "type": "image_url",
                "image_url": {"url": f"data:{img_type};base64,{b64_img}"}
            })

        api_messages.append({"role": "user", "content": user_content})

        try:
            response = client.chat.completions.create(
                model="openrouter/free",
                messages=api_messages,
                stream=True
            )

            for chunk in response:
                content = chunk.choices[0].delta.content or ""
                full_response += content
                message_placeholder.markdown(full_response + "▌")

            # ফাইনাল রেসপন্স মাত্র একবার প্রিন্ট হবে
            message_placeholder.markdown(full_response)

        except Exception as e:
            full_response = f"সার্ভার এরর: {str(e)}"
            message_placeholder.error(full_response)

    st.session_state.messages.append({"role": "assistant", "content": full_response})
