
import streamlit as st
from google import genai
from google.genai import types

# -----------------------------------------
# 1. 기본 설정
# -----------------------------------------
st.set_page_config(
    page_title="AI 소감문 작성 도우미",
    page_icon="✍️",
    layout="wide"
)

MODEL_NAME = "gemini-3.8-flash"

st.title("✍️ AI 소감문 작성 도우미")
st.caption("교육 내용을 정리하고 나만의 진솔한 소감문을 만들어 보세요!")

st.divider()

# -----------------------------------------
# 2. Gemini API 연결
# -----------------------------------------
def get_api_key():
    try:
        secret = st.secrets.get("gemini_api")

        # gemini_api 자체가 문자열인 경우
        if isinstance(secret, str):
            return secret

        # gemini_api가 딕셔너리 형태인 경우
        if secret:
            return (
                secret.get("api_key")
                or secret.get("key")
                or secret.get("GEMINI_API_KEY")
            )

        return None

    except Exception:
        return None


# -----------------------------------------
# 3. 소감문 단어 30개
# -----------------------------------------
word_categories = {
    "📚 1. 배움과 깨달음": {
        "통찰": "사물이나 현상을 꿰뚫어 봄",
        "함양": "능력이나 품성 등을 길러냄",
        "내면화": "외부의 지식이나 가치를 자기 것으로 깊이 받아들임",
        "전환점": "어떤 흐름이나 방향이 바뀌는 계기",
        "재고(再考)": "어떤 일에 대하여 다시 깊이 생각함",
        "시야": "사물을 보고 이해하는 범위",
        "고취": "의욕이나 정신 등을 북돋워 일으킴",
        "체득": "몸소 체험하여 터득함"
    },
    "💗 2. 감동과 정서": {
        "울림": "마음에 깊이 와닿아 생기는 감동",
        "경외감": "공경하면서 두려워하는 마음",
        "유대감": "서로 연결되어 있다는 느낌",
        "공감대": "서로 같은 생각을 가지게 되는 영역",
        "진정성": "참되고 애틋한 마음이나 태도",
        "벅차오름": "감동이나 기쁨이 가슴에 가득 참",
        "여운": "일이 끝난 뒤에도 남아 있는 감동이나 느낌"
    },
    "💪 3. 태도와 노력": {
        "주도적": "주동이 되어 이끌어 나가는 태도",
        "역지사지": "처지를 바꾸어 생각함",
        "이타심": "남을 위하고 배려하는 마음",
        "인내심": "괴로움이나 어려움을 참고 견디는 마음",
        "시행착오": "여러 번의 실패를 거듭하면서 올바른 방법을 찾아가는 과정",
        "협력": "힘을 합하여 서로 도움",
        "헌신": "몸과 마음을 바쳐 있는 힘을 다함"
    },
    "🚀 4. 다짐과 미래": {
        "밑거름": "어떤 일을 이루는 데 바탕이 되는 것",
        "원동력": "어떤 일을 해내는 데 필요한 힘",
        "실천": "생각한 바를 실제로 행함",
        "정진": "목적을 향해 힘써 나아감",
        "도약": "더 높은 단계로 발전함",
        "마중물": "큰 성과를 이끌어 내기 위해 먼저 베푸는 작은 계기",
        "발판": "어떤 일을 해 나가는 데 바탕이 되는 조건",
        "지향점": "뜻이 쏠리어 향하는 목표"
    }
}

# -----------------------------------------
# 4. 사용자 입력
# -----------------------------------------
st.subheader("📝 소감문 작성 정보")

education_name = st.text_input(
    "교육명",
    placeholder="예: 인공지능과 미래 사회 교육"
)

target_length = st.number_input(
    "최소 글자 수 (공백 포함)",
    min_value=100,
    max_value=3000,
    value=500,
    step=100
)

st.divider()

# -----------------------------------------
# 5. 단어 선택
# -----------------------------------------
st.subheader("💡 소감문에 활용할 핵심 단어")
st.write("아래 4개 분야에서 총 5~20개를 선택해 주세요.")

selected_words = []

for category, words in word_categories.items():

    with st.expander(category, expanded=True):

        # 단어와 뜻을 함께 표시
        word_options = [
            f"{word} - {meaning}"
            for word, meaning in words.items()
        ]

        selected = st.multiselect(
            category + " 단어 선택",
            options=word_options,
            key=category,
            placeholder="활용할 단어를 선택하세요."
        )

        # 선택된 단어에서 단어 부분만 추출
        for item in selected:
            selected_words.append(item.split(" - ")[0])

# 선택 개수 표시
word_count = len(selected_words)

col1, col2 = st.columns(2)

with col1:
    st.metric("현재 선택한 단어", f"{word_count}개")

with col2:
    if 5 <= word_count <= 20:
        st.success("단어 선택 완료!")
    else:
        st.warning("5~20개를 선택해야 합니다.")

# -----------------------------------------
# 6. 개인 소감 입력
# -----------------------------------------
st.divider()

st.subheader("💬 나의 개인 소감 (선택 사항)")

personal_opinion = st.text_area(
    "교육을 듣고 느낀 점이나 기억에 남는 내용을 적어보세요.",
    placeholder=(
        "예: 평소에는 인공지능을 단순한 기술이라고 생각했지만 "
        "이번 교육을 통해 우리 생활에 미치는 영향이 크다는 것을 알게 되었다."
    ),
    height=130
)

st.caption("※ 입력하지 않아도 소감문을 생성할 수 있습니다.")

# -----------------------------------------
# 7. Gemini 소감문 생성 함수
# -----------------------------------------
def generate_review(client, education, length, words, opinion):

    selected_word_text = ", ".join(words)

    if opinion.strip():
        opinion_instruction = f"""
        학생이 직접 입력한 개인 소감:
        {opinion}

        반드시 이 내용을 소감문의 핵심 근거로 활용하세요.
        학생이 말하지 않은 구체적인 경험이나 사실을 지어내지 마세요.
        입력한 생각과 느낌을 자연스럽게 확장하세요.
        """
    else:
        opinion_instruction = """
        학생의 개인 소감은 입력되지 않았습니다.
        교육명과 선택한 단어를 바탕으로 일반적인 학습 소감문을 작성하세요.
        학생이 실제로 경험하지 않았을 구체적인 사건이나 활동을
        경험했다고 꾸며내지 마세요.
        """

    prompt = f"""
    당신은 한국 중고등학생의 교육 소감문 작성을 돕는 글쓰기 도우미입니다.

    다음 조건에 맞게 소감문을 작성하세요.

    [작성 정보]
    교육명: {education}
    최소 글자 수: {length}자 (공백 포함)
    선택한 핵심 단어: {selected_word_text}

    [개인 소감]
    {opinion_instruction}

    [작성 규칙]

    1. 학생이 직접 작성한 것처럼 자연스럽고 진솔하게 작성하세요.
    2. 지나치게 어려운 문장이나 인위적인 표현을 피하세요.
    3. 교육을 통해 무엇을 배우고 깨달았는지 설명하세요.
    4. 느낀 점과 생각의 변화를 구체적으로 표현하세요.
    5. 앞으로의 다짐과 실천 계획으로 글을 마무리하세요.
    6. 선택한 단어를 억지로 나열하지 말고 문맥에 맞게 활용하세요.
    7. 선택한 단어를 가능한 한 많이 자연스럽게 활용하세요.
    8. 같은 표현을 반복하지 마세요.
    9. 실제로 제공되지 않은 교육 내용이나 경험을 사실처럼 만들어내지 마세요.
    10. 반드시 공백을 포함하여 {length}자 이상 작성하세요.
    11. 목표 글자 수보다 약간 넉넉하게 작성하세요.

    [출력 형식]

    소감문 본문만 출력하세요.
    별도의 해설이나 AI의 설명은 작성하지 마세요.
    """

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.75,
            max_output_tokens=min(8192, max(1500, length * 4))
        )
    )

    result = (response.text or "").strip()

    if not result:
        raise ValueError("AI가 빈 결과를 반환했습니다.")

    # 최소 글자 수 검사 및 보완
    for attempt in range(2):

        if len(result) >= length:
            break

        revise_prompt = f"""
        다음 소감문을 자연스럽게 확장하세요.

        반드시 공백 포함 {length}자 이상으로 작성하세요.
        기존 내용의 핵심 의미를 유지하세요.
        같은 문장을 반복하거나 불필요한 문장으로 글자 수를 채우지 마세요.
        새로운 개인 경험이나 사실을 만들어내지 마세요.

        현재 글자 수: {len(result)}자

        [기존 소감문]
        {result}

        수정된 소감문 본문만 출력하세요.
        """

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=revise_prompt,
            config=types.GenerateContentConfig(
                temperature=0.5,
                max_output_tokens=min(8192, max(2000, length * 5))
            )
        )

        revised = (response.text or "").strip()

        if revised:
            result = revised

    return result


# -----------------------------------------
# 8. 소감문 생성 버튼
# -----------------------------------------
st.divider()

if st.button("✨ AI 소감문 생성하기", type="primary", use_container_width=True):

    # 입력값 확인
    if not education_name.strip():
        st.error("교육명을 입력해 주세요.")

    elif not 5 <= word_count <= 20:
        st.error("핵심 단어를 최소 5개, 최대 20개 선택해 주세요.")

    else:

        api_key = get_api_key()

        if not api_key:
            st.error(
                "Gemini API 키를 찾을 수 없습니다. "
                "Streamlit Secrets의 gemini_api 설정을 확인해 주세요."
            )

        else:
            try:
                client = genai.Client(api_key=api_key)

                with st.spinner("AI가 진솔한 소감문을 작성하고 있습니다... ✍️"):

                    result = generate_review(
                        client,
                        education_name,
                        int(target_length),
                        selected_words,
                        personal_opinion
                    )

                st.session_state["review_result"] = result
                st.session_state["review_education"] = education_name

                st.success("소감문이 완성되었습니다!")

                if len(result) < target_length:
                    st.warning(
                        "목표 글자 수에 미치지 못했습니다. "
                        "아래 편집창에서 내용을 보충해 주세요."
                    )

            except Exception as e:
                st.error(f"소감문 생성 중 오류가 발생했습니다: {e}")

# -----------------------------------------
# 9. 소감문 출력 및 수정
# -----------------------------------------
if "review_result" in st.session_state:

    st.divider()

    st.subheader("📖 완성된 소감문")

    st.write(
        "AI가 작성한 소감문을 아래 편집창에서 자유롭게 수정할 수 있습니다."
    )

    edited_review = st.text_area(
        "소감문 편집",
        value=st.session_state["review_result"],
        height=400,
        key="editable_review"
    )

    # 편집한 내용 저장
    st.session_state["review_result"] = edited_review

    current_length = len(edited_review)

    col1, col2 = st.columns(2)

    with col1:
        st.metric("현재 글자 수 (공백 포함)", f"{current_length}자")

    with col2:
        if current_length >= target_length:
            st.success("목표 글자 수 달성!")
        else:
            st.warning(
                f"목표보다 {int(target_length) - current_length}자 부족합니다."
            )

    # 복사 기능
    st.markdown("### 📋 소감문 복사")

    st.caption(
        "아래 코드 상자의 오른쪽 위 복사 아이콘을 누르면 "
        "수정된 소감문을 복사할 수 있습니다."
    )

    st.code(edited_review, language=None)

    # TXT 다운로드
    st.markdown("### 💾 TXT 파일 다운로드")

    safe_name = "".join(
        c for c in st.session_state["review_education"]
        if c.isalnum() or c in (" ", "_", "-")
    ).strip()

    st.download_button(
        label="📥 소감문 TXT 다운로드",
        data=edited_review.encode("utf-8-sig"),
        file_name=f"{safe_name or '소감문'}_소감문.txt",
        mime="text/plain",
        use_container_width=True
    )

    # 새 소감문 작성
    if st.button("🔄 새 소감문 작성하기", use_container_width=True):
        st.session_state.pop("review_result", None)
        st.session_state.pop("review_education", None)
        st.session_state.pop("editable_review", None)
        st.rerun()

# -----------------------------------------
# 10. 하단 안내
# -----------------------------------------
st.divider()

st.caption(
    "🤖 본 웹앱은 Gemini AI를 활용하여 소감문 작성을 지원합니다. "
    "생성된 내용은 직접 확인하고 자신의 생각에 맞게 수정해 주세요."
)

