import streamlit as st
from groq import Groq
import os
import re
import sqlite3
import random

# API 키 및 클라이언트 설정
client = Groq(api_key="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")

st.set_page_config(page_title="Zeta | 파댱이", page_icon="🦖", layout="centered")

# --- Zeta Pro CSS: 디자인 완성도 업그레이드 ---
st.markdown("""
    <style>
    .stApp { background-color: #000000; color: #ffffff; }
    header {visibility: hidden;}
    .block-container { padding-top: 1rem; max-width: 500px; }
    
    /* 상단 프로필 구역 */
    .char-header { text-align: center; padding: 25px 0; border-bottom: 1px solid #1a1a1a; margin-bottom: 20px; }
    .char-name { font-size: 1.6rem; font-weight: 800; color: #ffffff; letter-spacing: -0.5px; }
    .char-status { font-size: 0.85rem; color: #6366f1; margin-top: 5px; font-weight: 500; }

    /* 대화창 디자인 (말풍선 없음) */
    .stChatMessage { background-color: transparent !important; border: none !important; margin-bottom: 2rem !important; padding: 0 !important; }
    .stChatMessage [data-testid="stChatMessageContent"] { font-size: 1.05rem; line-height: 1.7; color: #efefef; }
    
    /* 이미지 둥글게 처리 */
    .stImage img { border-radius: 20px; border: 1px solid #222; }

    /* 퀵 버튼 스타일 */
    .stButton>button { 
        border-radius: 30px; 
        background-color: #111; 
        color: #999; 
        border: 1px solid #333; 
        font-size: 0.8rem;
        transition: 0.2s;
    }
    .stButton>button:hover { border-color: #6366f1; color: white; background-color: #111; }

    /* 하단 입력창 고정 및 제타 스타일화 */
    .stChatInputContainer { background-color: #000 !important; }
    div[data-testid="stChatInput"] { border: 1px solid #222 !important; border-radius: 25px !important; background-color: #0a0a0a !important; }
    </style>
    
    <div class="char-header">
        <div class="char-name">파댱이</div>
        <div class="char-status">● 츤데레 모드 가동 중</div>
    </div>
    """, unsafe_allow_html=True)

# --- 데이터 관리 ---
conn = sqlite3.connect('chat_history.db', check_same_thread=False)
c = conn.cursor()
c.execute('CREATE TABLE IF NOT EXISTS history (role TEXT, content TEXT, img_file TEXT)')
conn.commit()

def save_message(role, content, img_file=""):
    c.execute("INSERT INTO history VALUES (?, ?, ?)", (role, content, img_file))
    conn.commit()

def find_actual_file(filename):
    if not filename: return None
    # 텍스트에서 숫자만 추출 (예: "이미지: 14.png" -> "14")
    nums = re.findall(r'\d+', filename)
    if not nums: return None
    num = nums[0]
    for ext in ['.png', '.jpg', '.jpeg', '.PNG', '.JPG']:
        path = f"{num}{ext}"
        if os.path.exists(path): return path
    return None

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": "뭐야, 또 왔어? 딱히 기다린 건 아니니까 용건이나 말해.", "img_file": "1.png"}]
if "last_img" not in st.session_state:
    st.session_state.last_img = "1"

# 메시지 출력
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        if m.get("img_file"): st.image(m["img_file"], width=300)
        st.markdown(m["content"])

# --- 하단 인터페이스 ---
st.write("")
cols = st.columns(4)
quick_prompts = ["오늘 뭐해?", "칭찬해줘", "배고파", "심심해"]
clicked_q = None
for i, q in enumerate(quick_prompts):
    if cols[i].button(q): clicked_q = q

user_input = st.chat_input("메시지를 입력하세요...")
final_input = clicked_q if clicked_q else user_input

if final_input:
    st.session_state.messages.append({"role": "user", "content": final_input})
    save_message("user", final_input)
    
    with st.chat_message("assistant"):
        try:
            with open("emoticons.txt", "r", encoding="utf-8") as f: emo_info = f.read()
            
            # [더 엄격해진 프롬프트]
            instruction = f"""너는 츤데레 성격의 '파댱이'다. 
            1. 말투: '냥' 말투 금지. '너'라고 부르고 무심하게 말하되 은근히 챙겨줘.
            2. 필수 금기: 한자, 영어, 제2외국어 절대 금지.
            3. 이미지 규칙: 최근 이미지({st.session_state.last_img})는 피해서 골라.
            
            [이모티콘 목록]
            {emo_info}
            
            출력 형식 (반드시 지킬 것):
            [내용] 답변내용
            [이미지] 숫자"""
            
            history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages[-8:]]
            
            res = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "system", "content": instruction}] + history,
                temperature=0.7
            )
            
            full_res = res.choices[0].message.content
            
            # 파싱 정밀화
            content_part = re.search(r'\[내용\]\s*(.*?)(\[이미지\]|$)', full_res, re.S)
            ans = content_part.group(1).strip() if content_part else full_res.split('[이미지]')[0]
            
            img_part = re.search(r'\[이미지\]\s*(\d+)', full_res)
            img_num = img_part.group(1) if img_part else str(random.randint(1,24))
            
            # 찌꺼기 텍스트(파일명 등) 최종 제거
            ans = re.sub(r'(:?\s?\d+\.png|이미지:|画像:).*', '', ans).strip()

            img_path = find_actual_file(img_num)
            if img_path:
                st.image(img_path, width=320)
                st.session_state.last_img = img_num
            
            st.markdown(ans)
            save_message("assistant", ans, img_path)
            st.session_state.messages.append({"role": "assistant", "content": ans, "img_file": img_path})
            st.rerun()
            
        except Exception as e:
            st.error(f"파댱이가 부끄러워서 도망갔어! 다시 말해줘.")
