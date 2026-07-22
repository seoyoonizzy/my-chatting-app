import streamlit as st
from openai import OpenAI

# ------------------------------------------------------
# 1) 기본 설정
# ------------------------------------------------------
st.set_page_config(page_title="솔라 AI 채팅", page_icon="💬")
st.title("💬 솔라 AI 데이터 분석 선생님")

# 시스템 프롬프트: AI의 성격을 정해주는 부분
SYSTEM_PROMPT = "너는 따뜻하고 친절한 데이터 분석 선생님이야. 반드시 순수 한국어로만 답해"

# ------------------------------------------------------
# 2) Solar API 클라이언트 만들기
#    - API 키는 절대 코드에 직접 쓰지 않고, secrets 금고에서 불러온다
#    - Streamlit Cloud에 올릴 때는 앱 설정 > Secrets 에 아래처럼 넣어야 함:
#      SOLAR_API_KEY = "여기에 실제 키"
# ------------------------------------------------------
try:
    api_key = st.secrets["SOLAR_API_KEY"]
except Exception:
    st.error("⚠️ Secrets에 SOLAR_API_KEY가 설정되어 있지 않아요. 앱 설정에서 키를 등록해 주세요.")
    st.stop()

client = OpenAI(
    api_key=api_key,
    base_url="https://api.upstage.ai/v1",  # Solar API 접속 주소
)

# ------------------------------------------------------
# 3) 세션에 대화 기록 저장하기
#    - st.session_state는 새로고침 전까지 값을 계속 기억해 줌
# ------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []  # 여기에 {"role": ..., "content": ...} 형태로 쌓임

# ------------------------------------------------------
# 4) 지금까지의 대화 내용을 화면에 말풍선으로 그려주기
# ------------------------------------------------------
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ------------------------------------------------------
# 5) 사용자 입력창
# ------------------------------------------------------
user_input = st.chat_input("궁금한 내용을 입력해 보세요!")

if user_input:
    # 5-1) 사용자 메시지를 세션 기록에 추가하고 화면에 표시
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # 5-2) API에 보낼 전체 메시지 목록 구성 (시스템 프롬프트 + 이전 대화 전체)
    api_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    api_messages.extend(st.session_state.messages)

    # 5-3) AI 답변을 말풍선으로 그리면서 스트리밍으로 받기
    with st.chat_message("assistant"):
        placeholder = st.empty()   # 글자가 실시간으로 채워질 빈 공간
        full_answer = ""           # 지금까지 받은 글자를 계속 이어붙일 변수

        try:
            # reasoning_effort="none" : 생각(추론) 기능을 꺼서 답을 빠르게 받기 위한 옵션
            stream = client.chat.completions.create(
                model="solar-open2",          # 모델 이름은 반드시 이 그대로 사용
                messages=api_messages,
                reasoning_effort="none",      # 추론 기능 끄기 (temperature 아님!)
                stream=True,                  # 스트리밍 응답 받기
            )

            for chunk in stream:
                # 각 조각(chunk)에서 새로 생긴 글자만 꺼내서 이어붙이기
                delta = chunk.choices[0].delta.content
                if delta:
                    full_answer += delta
                    placeholder.markdown(full_answer + "▌")  # 타이핑 커서 느낌 추가

            placeholder.markdown(full_answer)  # 완료되면 커서 제거하고 최종본 표시

            # 5-4) 완성된 AI 답변을 세션 기록에 저장 (다음 대화에서 기억하도록)
            st.session_state.messages.append({"role": "assistant", "content": full_answer})

        except Exception:
            # 어떤 이유로든 요청이 실패하면, 에러 화면 대신 친절한 한국어 안내 표시
            friendly_message = (
                "죄송해요, 지금은 답변을 가져오는 데 문제가 생겼어요 😥\n\n"
                "잠시 후에 다시 한 번 질문해 주시겠어요? "
                "문제가 계속되면 API 키 설정이나 인터넷 연결을 확인해 주세요."
            )
            placeholder.markdown(friendly_message)
            st.session_state.messages.append({"role": "assistant", "content": friendly_message})
