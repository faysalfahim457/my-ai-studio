import streamlit as st
from openai import OpenAI
import os
import base64
import zipfile
import io

# ১. পেজ সেটআপ
st.set_page_config(
    page_title="Ultimate AI Studio",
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
        background: #eef2f6;
        padding: 5px 12px;
        border-radius: 6px;
        margin-bottom: 6px;
        font-size: 13px;
        color: #1f2937;
        border: 1px solid #d1d5db;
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

# ৩. জিপ (.zip) ফাইল প্রসেস করার ফাংশন
def extract_zip_content(zip_bytes):
    extracted_text = []
    file_tree = []
    max_chars = 120_000 # নিরাপদ কনটেক্সট লিমিট
    current_chars = 0
    
    ignore_dirs = ['node_modules', '.git', '__pycache__', 'dist', 'build', 'vendor']
    code_extensions = ['.html', '.css', '.js', '.py', '.php', '.json', '.sql', '.txt', '.md', '.jsx', '.tsx', '.vue']

    try:
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
            all_files = z.namelist()
            file_tree = [f for f in all_files if not f.endswith('/')]
            
            for fname in file_tree:
                # অপ্রয়োজনীয় ফোল্ডার স্কিপ করা
                if any(ignored in fname for ignored in ignore_dirs):
                    continue
                
                ext = os.path.splitext(fname)[1].lower()
                if ext in code_extensions:
                    try:
                        content = z.read(fname).decode('utf-8', errors='ignore')
                        if current_chars + len(content) <= max_chars:
                            extracted_text.append(f"\n--- ফাইল: {fname} ---\n```{ext[1:]}\n{content}\n```")
                            current_chars += len(content)
                        else:
                            extracted_text.append(f"\n--- ফাইল: {fname} (ফাইলটি বড় হওয়ায় সংক্ষিপ্ত করা হয়েছে) ---")
                    except Exception:
                        pass
        
        # প্রজেক্ট স্ট্রাকচার তৈরি
        summary = f"📦 [জিপ ফাইল প্রজেক্ট]\nমোট ফাইল সংখ্যা: {len(file_tree)}টি\n\n**ফাইল স্ট্রাকচার (ট্রি):**\n"
        summary += "\n".join([f"- {f}" for f in file_tree[:35]])
        if len(file_tree) > 35:
            summary += f"\n... এবং আরও {len(file_tree)-35}টি ফাইল।"
        
        full_context = summary + "\n\n**এক্সট্রাক্ট করা মূল কোড ফাইলসমূহ:**\n" + "\n".join(extracted_text)
        return full_context, len(file_tree)
    except Exception as e:
        return f"[জিপ ফাইল এক্সট্রাক্ট করতে ত্রুটি: {str(e)}]", 0

# ৪. সাইডবার (একক শক্তিশালী মডেল ও হিস্ট্রি)
with st.sidebar:
    st.markdown("### 🤖 এআই ইঞ্জিন")
    st.success("🟢 **অল-ইন-ওয়ান অটো এআই (অনলাইন)**")
    st.caption("ছবি, যেকোনো কোড ও পুরো জিপ (.zip) ফাইল বিশ্লেষণকারী মডেল।")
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

# ৫. সেশন স্টেট
if "messages" not in st.session_state:
    st.session_state.messages = []

if "history_titles" not in st.session_state:
    st.session_state.history_titles = []

# ৬. চ্যাট হিস্ট্রি প্রদর্শন
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            if msg.get("image_bytes"):
                st.image(msg["image_bytes"], width=220, caption="সংযুক্ত ছবি")
            if msg.get("badge"):
                st.markdown(f"<div class='file-badge'>{msg['badge']}</div>", unsafe_allow_html=True)
            if msg.get("content"):
                st.markdown(msg["content"])
        else:
            st.markdown(msg["content"])

# ৭. ইনপুট বক্স (কোনো ফাইল বাধা নেই - ছবি, জিপ, কোড সব সাপোর্ট করবে)
prompt_data = st.chat_input(
    placeholder="এখানে লিখুন... (+ চেপে ছবি, কোড বা জিপ ফাইল দিন)",
    accept_file="multiple"
)

# ৮. ইউজার ইনপুট ও প্রসেসিং
if prompt_data:
    user_text = prompt_data.text if hasattr(prompt_data, "text") else str(prompt_data)
    files = prompt_data.files if hasattr(prompt_data, "files") else []
    
    img_data = None
    img_type = None
    file_badges = []
    file_context_text = ""

    if files:
        for f in files:
            fname = f.name
            fext = os.path.splitext(fname)[1].lower()

            # ১. ছবি ফাইল হলে
            if fext in [".png", ".jpg", ".jpeg", ".webp"]:
                img_data = f.getvalue()
                img_type = f.type
                file_badges.append(f"🖼️ ছবি: {fname}")

            # ২. জিপ (.zip) ফাইল হলে (ভেতরের হাজার ফাইল স্ক্যান করা)
            elif fext == ".zip":
                zip_summary, count = extract_zip_content(f.getvalue())
                file_context_text += f"\n\n{zip_summary}\n"
                file_badges.append(f"📦 জিপ ফাইল: {fname} ({count}টি ফাইল স্ক্যান করা হয়েছে)")

            # ৩. সাধারণ কোড বা টেক্সট ফাইল হলে
            else:
                try:
                    txt = f.getvalue().decode("utf-8", errors="ignore")
                    file_context_text += f"\n\n--- ফাইল: {fname} ---\n```{fext[1:] if fext else 'txt'}\n{txt}\n```\n"
                    file_badges.append(f"📄 ফাইল: {fname}")
                except Exception:
                    file_badges.append(f"⚠️ {fname} পড়া যায়নি")

    display_title = user_text if user_text else (file_badges[0] if file_badges else "সংযুক্ত ফাইল")
    st.session_state.history_titles.append(display_title)

    badge_str = " | ".join(file_badges) if file_badges else None

    # মেসেজ সংরক্ষণ
    st.session_state.messages.append({
        "role": "user",
        "content": user_text,
        "image_bytes": img_data,
        "badge": badge_str
    })

    # স্ক্রিনে ইউজারের মেসেজ দেখানো
    with st.chat_message("user"):
        if img_data:
            st.image(img_data, width=220, caption="সংযুক্ত ছবি")
        if badge_str:
            st.markdown(f"<div class='file-badge'>{badge_str}</div>", unsafe_allow_html=True)
        if user_text:
            st.markdown(user_text)

    # এআই-এর প্রসেসিং
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""

        api_messages = [
            {
                "role": "system",
                "content": (
                    "You are an elite software architect and full-stack engineer. "
                    "You can read whole project ZIP files, inspect codebases, find bugs, and explain logic. "
                    "LANGUAGE RULE: Output pure, natural, fluent Bengali or clean English without any Chinese, Korean, or broken characters. "
                    "CODE RULE: Output full, complete, production-ready code organized with filenames like '### 1. filename.ext'. "
                    "When given a zip file, explain its structure and answer the user's questions or update the code as requested."
                )
            }
        ]

        # পূর্বের চ্যাট মেমোরি
        for m in st.session_state.messages[:-1]:
            if m.get("content"):
                api_messages.append({"role": m["role"], "content": m["content"]})

        # বর্তমান প্রম্পট
        combined_prompt = f"{file_context_text}\n{user_text}".strip()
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
            # openrouter/free দিয়ে অটোমেটিক ফ্রি কল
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
