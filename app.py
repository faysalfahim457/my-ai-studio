import streamlit as st
from openai import OpenAI
import os
import base64

# ১. পেজ কনফিগারেশন
st.set_page_config(
    page_title="Personal AI Studio",
    page_icon="⚡",
    layout="wide"
)

# কাস্টম স্টাইলিং
st.markdown("""
    <style>
    .stChatFloatingInputContainer {padding-bottom: 20px;}
    </style>
""", unsafe_allow_html=True)

st.title("⚡ আলটিমেট পার্সোনাল এআই স্টুডিও")

# ২. OpenRouter API Key লোড করা
api_key = os.environ.get("OPENROUTER_API_KEY")

if not api_key:
    st.error("⚠️ OPENROUTER_API_KEY পাওয়া যায়নি! Render-এর Environment Variables চেক করুন।")
    st.stop()

# OpenRouter ক্লায়েন্ট
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=api_key,
    default_headers={
        "HTTP-Referer": "https://render.com",
        "X-Title": "My Personal AI Studio",
    }
)

# ৩. সাইডবার সেটিংস ও মডেল সিলেকশন
with st.sidebar:
    st.header("⚙️ মডেল নির্বাচন")
    model_choice = st.selectbox(
        "আপনার কাজের মডেলটি বেছে নিন:",
        [
            "🎨 স্ক্রিনশট থেকে ওয়েবসাইট ক্লোন (Gemini 2.0 Flash)",
            "💻 প্রফেশনাল ওয়েব কোডিং (Qwen 2.5 Coder)",
            "🧠 জটিল লজিক ও ডিবাগিং (DeepSeek R1)",
            "⚡ অল-ইন-ওয়ান সুপারফাস্ট (DeepSeek V3)"
        ],
        index=0
    )

    # মডেল আইডি ম্যাপিং (১০০% ফ্রি মডেল)
    model_map = {
        "🎨 স্ক্রিনশট থেকে ওয়েবসাইট ক্লোন (Gemini 2.0 Flash)": "google/gemini-2.0-flash-exp:free",
        "💻 প্রফেশনাল ওয়েব কোডিং (Qwen 2.5 Coder)": "qwen/qwen-2.5-coder-32b-instruct:free",
        "🧠 জটিল লজিক ও ডিবাগিং (DeepSeek R1)": "deepseek/deepseek-r1:free",
        "⚡ অল-ইন-ওয়ান সুপারফাস্ট (DeepSeek V3)": "deepseek/deepseek-chat:free"
    }
    
    selected_model = model_map[model_choice]
    st.caption(f"অ্যাক্টিভ মডেল: `{selected_model}`")

    st.divider()
    st.subheader("🖼️ স্ক্রিনশট আপলোড")
    uploaded_image = st.file_uploader(
        "ডিজাইন ক্লোন করার জন্য স্ক্রিনশট দিন:", 
        type=["png", "jpg", "jpeg"]
    )
    if uploaded_image:
        st.image(uploaded_image, caption="আপলোড করা প্রিভিউ", use_container_width=True)
        st.info("💡 মনে রাখবেন: স্ক্রিনশট থেকে কোড বানাতে মডেল হিসেবে অবশ্যই 'Gemini 2.0 Flash' সিলেক্ট রাখবেন।")

# ৪. চ্যাট মেমোরি ইনিশিয়ালাইজ করা
if "messages" not in st.session_state:
    st.session_state.messages = []

# পূর্বের চ্যাট স্ক্রিনে দেখানো
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# ৫. ইউজার ইনপুট ও এআই রেসপন্স
if prompt := st.chat_input("কী বানাতে চান বা ওয়েবসাইট সম্পর্কে বিস্তারিত লিখুন..."):
    # ইউজারের প্রম্পট যোগ করা
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # এআই-এর রেসপন্স জেনারেট করা
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""

        # সিস্টেম প্রম্পট (যা কোড কাটিং বা সংক্ষেপ করা বন্ধ করবে)
        api_messages = [
            {
                "role": "system",
                "content": (
                    "You are an expert full-stack developer and pixel-perfect UI designer. "
                    "When building websites, always write full, production-ready, beautiful code using modern HTML5, Tailwind CSS, and JavaScript. "
                    "If given an image or screenshot, clone the layout, exact colors, spacing, and buttons accurately. "
                    "NEVER omit code, never write placeholders like '/* code here */', and output complete ready-to-run files."
                )
            }
        ]

        # পুরনো টেক্সট হিস্ট্রি যোগ করা (মেমোরি সেভ রাখতে)
        for msg in st.session_state.messages[:-1]:
            api_messages.append({"role": msg["role"], "content": msg["content"]})

        # বর্তমান মেসেজ তৈরি (ছবি থাকলে ছবিসহ)
        user_content = [{"type": "text", "text": prompt}]
        
        if uploaded_image:
            image_bytes = uploaded_image.getvalue()
            base64_encoded = base64.b64encode(image_bytes).decode("utf-8")
            user_content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:{uploaded_image.type};base64,{base64_encoded}"
                }
            })

        api_messages.append({"role": "user", "content": user_content})

        # ওপেনরাউটার API কল (লাইভ স্ট্রিমিং সহ)
        try:
            response = client.chat.completions.create(
                model=selected_model,
                messages=api_messages,
                stream=True
            )

            for chunk in response:
                delta = chunk.choices[0].delta.content or ""
                full_response += delta
                message_placeholder.markdown(full_response + "▌")
            
            message_placeholder.markdown(full_response)

        except Exception as e:
            error_msg = f"সার্ভার এরর: {str(e)}"
            st.error(error_msg)
            full_response = "মডেল রেসপন্স করতে পারেনি। সাইডবার থেকে অন্য মডেল সিলেক্ট করে আবার চেষ্টা করুন।"

    st.session_state.messages.append({"role": "assistant", "content": full_response})
