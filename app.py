import streamlit as st
from openai import OpenAI
import os
import base64

# ১. পেজ সেটআপ
st.set_page_config(
    page_title="Personal AI Studio",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ক্লিন CSS
st.markdown("""
    <style>
    .block-container {padding-top: 1rem; padding-bottom: 5rem;}
    [data-testid="stChatMessage"] {padding: 0.8rem 1rem;}
    .file-badge {
        display: inline-block;
        background: #f0f2f6;
        padding: 4px 10px;
        border-radius: 6px;
        margin-bottom: 6px;
        font-size: 13px;
        color: #31333F;
    }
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
    st.error("⚠️ OPENROUTER_API_KEY পাওয়া যায়নি! Render সেটিংসে এটি যোগ করুন।")
    st.stop()

client = get_client(api_key)

# ৩. সাইডবার (একক শক্তিশালী স্থায়ী মডেল ও হিস্ট্রি)
with st.sidebar:
    st.markdown("### 🤖 এআই ইঞ্জিন")
    st.success("🟢 **অল-ইন-ওয়ান অটো এআই (সবসময় সচল)**")
    st.caption("কোডিং, জটিল লজিক, স্ক্রিনশট ক্লোন ও বড় ফাইল পড়ার পারফেক্ট মডেল।")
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

# ৫. চ্যাট হিস্ট্রি ডিসপ্লে (একবার আসবে এবং কোডে কপি বাটন থাকবে)
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            if msg.get("image_bytes"):
                st.image(msg["image_bytes"], width=220, caption="সংযুক্ত স্ক্রিনশট")
            if msg.get("file_name"):
                st.markdown(f"<div class='file-badge'>📄 সংযুক্ত ফাইল: <b>{msg['file_name']}</b></div>", unsafe_allow_html=True)
            if msg.get("content"):
                st.markdown(msg["content"])
        else:
            st.markdown(msg["content"])

# ৬. ইনপুট বক্স (ছবি ও সব ধরনের কোড/টেক্সট ফাইল সাপোর্ট)
prompt_data = st.chat_input(
    placeholder="এখানে লিখুন... (ছবি বা কোড ফাইল আপলোড করতে পারেন)",
    accept_file=True,
    file_type=["png", "jpg", "jpeg", "txt", "html", "css", "js", "py", "json", "php", "md", "sql"]
)

# ৭. ইউজার ইনপুট ও প্রসেসিং
if prompt_data:
    user_text = prompt_data.text if hasattr(prompt_data, "text") else str(prompt_data)
    files = prompt_data.files if hasattr(prompt_data, "files") else []
    
    img_data = None
    img_type = None
    attached_file_name = None
    file_content_text = ""

    if files:
        f = files[0]
        attached_file_name = f.name
        file_ext = attached_file_name.split(".")[-1].lower()

        # ইমেজ ফাইল হলে
        if file_ext in ["png", "jpg", "jpeg"]:
            img_data = f.getvalue()
            img_type = f.type
        # কোড বা বড় ফাইল হলে সম্পূর্ণ রিড করা
        else:
            try:
                decoded_content = f.getvalue().decode("utf-8", errors="ignore")
                file_content_text = f"\n\n--- সংযুক্ত ফাইল: {attached_file_name} ---\n```{file_ext}\n{decoded_content}\n```\n"
            except Exception:
                file_content_text = f"\n\n[ফাইল: {attached_file_name} পড়া যায়নি]"

    display_title = user_text if user_text else f"ফাইল: {attached_file_name}"
    st.session_state.history_titles.append(display_title)

    # ইউজারের চ্যাটে সংরক্ষণ
    st.session_state.messages.append({
        "role": "user",
        "content": user_text,
        "image_bytes": img_data,
        "file_name": attached_file_name if not img_data else None
    })

    # স্ক্রিনে ইউজারের মেসেজ ও ফাইল দেখানো
    with st.chat_message("user"):
        if img_data:
            st.image(img_data, width=220, caption="সংযুক্ত স্ক্রিনশট")
        if attached_file_name and not img_data:
            st.markdown(f"<div class='file-badge'>📄 সংযুক্ত ফাইল: <b>{attached_file_name}</b></div>", unsafe_allow_html=True)
        if user_text:
            st.markdown(user_text)

    # এআই-এর প্রসেসিং
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""

        # পারফেক্ট ভাষা ও কোডিং নিশ্চিত করার কঠোর সিস্টেম প্রম্পট
        api_messages = [
            {
                "role": "system",
                "content": (
                    "You are an elite full-stack developer and AI engineer. "
                    "CRITICAL LANGUAGE RULE: Respond strictly in pure, natural, fluent Bengali or clean English. "
                    "NEVER output Chinese, Korean, Arabic, or corrupted characters in Bengali text. "
                    "CODE RULE: Organize code files like Google AI Studio (e.g., '### 1. index.html' followed by markdown code blocks). "
                    "Never shorten or omit code. Provide complete, production-ready, beautiful code. "
                    "If analyzing or updating uploaded files, explain clearly in Bengali and output the updated working code. "
                    "If a screenshot is provided, clone its layout, colors, and design pixel-by-pixel."
                )
            }
        ]

        # পূর্বের কথোপকথন
        for m in st.session_state.messages[:-1]:
            if m.get("content"):
                api_messages.append({"role": m["role"], "content": m["content"]})

        # বর্তমান প্রম্পট
        combined_prompt = f"{file_content_text}\n{user_text}".strip()
        user_content = []
        if combined_prompt:
            user_content.append({"type": "text", "text": combined_prompt})
            
        if img_data:
            b64_img = base64.b64encode(img_data).decode("utf-8")
            user_content.append({
                "type": "image_url",
                "image_url": {"url": f"data:{img_type};base64,{b64_img}"}
            })

        api_messages.append({"role": "user", "content": user_content})

        try:
            # openrouter/free হচ্ছে একমাত্র মডেল যা কখনো 404 হবে না
            # temperature=0.3 ভাষার বিকৃতি ও উল্টাপাল্টা অক্ষর আসা বন্ধ করবে
            response = client.chat.completions.create(
                model="openrouter/free",
                messages=api_messages,
                temperature=0.3,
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
