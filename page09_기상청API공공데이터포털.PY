import streamlit as st
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import pandas as pd

# -----------------------------
# 기본 설정
# -----------------------------
st.set_page_config(
    page_title="오늘의 날씨",
    page_icon="🌤️",
    layout="wide"
)

KST = ZoneInfo("Asia/Seoul")
now = datetime.now(KST)

st.title("🌤️ 오늘의 날씨")
st.caption("기상청 API로 확인하는 오늘과 3일간의 날씨")

# -----------------------------
# 도시별 기상청 격자 좌표
# nx, ny: 기상청 예보 격자
# -----------------------------
CITIES = {
    "서울": (60, 127),
    "부산": (98, 76),
    "인천": (55, 124),
    "대구": (89, 90),
    "광주": (58, 74),
    "대전": (67, 100),
    "울산": (102, 84),
    "세종": (66, 103),
    "수원": (60, 121),
    "춘천": (73, 134),
    "강릉": (92, 131),
    "청주": (69, 106),
    "전주": (63, 89),
    "포항": (102, 94),
    "제주": (52, 38),
}

# -----------------------------
# 날씨 설명
# -----------------------------
def weather_text(sky, pty):
    sky = str(sky) if sky is not None else "3"
    pty = str(pty) if pty is not None else "0"

    # 강수형태
    pty_text = {
        "0": "없음",
        "1": "비",
        "2": "비/눈",
        "3": "눈",
        "4": "소나기",
        "5": "빗방울",
        "6": "빗방울/눈날림",
        "7": "눈날림",
    }

    # 하늘상태
    sky_text = {
        "1": "맑음",
        "3": "구름 조금",
        "4": "흐림",
    }

    if pty != "0":
        return pty_text.get(pty, "강수")

    return sky_text.get(sky, "날씨 정보")


def weather_icon(sky, pty):
    pty = str(pty) if pty is not None else "0"
    sky = str(sky) if sky is not None else "3"

    if pty == "1":
        return "🌧️"
    elif pty == "2":
        return "🌨️"
    elif pty == "3":
        return "❄️"
    elif pty == "4":
        return "🌦️"
    elif pty in ["5", "6", "7"]:
        return "🌧️"

    if sky == "1":
        return "☀️"
    elif sky == "3":
        return "⛅"
    elif sky == "4":
        return "☁️"

    return "🌤️"


# -----------------------------
# 옷차림 추천
# -----------------------------
def clothing_recommendation(temp, pty):
    if temp is None:
        return "기온 정보를 확인할 수 없어 옷차림 추천이 어렵습니다."

    temp = float(temp)
    pty = str(pty)

    if temp >= 28:
        text = "가벼운 반팔과 시원한 옷을 추천해요."
    elif temp >= 23:
        text = "반팔이나 얇은 옷이 좋아요."
    elif temp >= 20:
        text = "얇은 긴팔이나 가벼운 겉옷을 추천해요."
    elif temp >= 17:
        text = "얇은 재킷이나 가디건을 챙겨보세요."
    elif temp >= 12:
        text = "재킷이나 바람막이를 챙기면 좋아요."
    elif temp >= 9:
        text = "코트나 따뜻한 겉옷이 필요해요."
    elif temp >= 5:
        text = "두꺼운 코트와 따뜻한 옷을 추천해요."
    else:
        text = "두꺼운 외투와 보온용품을 챙겨보세요."

    if pty != "0":
        text += " 비나 눈에 대비해 우산도 챙겨주세요."

    return text


# -----------------------------
# API 요청
# -----------------------------
def api_request(endpoint, params, api_key):
    url = (
        "https://apis.data.go.kr/1360000/"
        "VilageFcstInfoService_2.0/"
        + endpoint
    )

    params["serviceKey"] = api_key
    params["dataType"] = "JSON"
    params["pageNo"] = 1
    params["numOfRows"] = 1000

    response = requests.get(
        url,
        params=params,
        timeout=20
    )

    response.raise_for_status()
    data = response.json()

    header = (
        data.get("response", {})
        .get("header", {})
    )

    if header.get("resultCode") != "00":
        raise Exception(
            header.get("resultMsg", "API 응답 오류")
        )

    items = (
        data.get("response", {})
        .get("body", {})
        .get("items", {})
        .get("item", [])
    )

    if isinstance(items, dict):
        items = [items]

    return items


# -----------------------------
# 최신 단기예보 발표시간 찾기
# -----------------------------
def forecast_base_times(current):
    cycles = [2, 5, 8, 11, 14, 17, 20, 23]

    # 발표시간보다 2시간 정도 여유를 두어
    # 데이터가 준비되지 않은 경우를 줄임
    reference = current - timedelta(hours=2)

    candidates = []

    for day_offset in range(2):
        date = (reference - timedelta(days=day_offset)).date()

        for hour in cycles:
            candidate = datetime(
                date.year,
                date.month,
                date.day,
                hour,
                tzinfo=KST
            )

            if candidate <= reference:
                candidates.append(candidate)

    candidates.sort(reverse=True)

    return candidates


# -----------------------------
# 실황 기온 가져오기
# -----------------------------
def get_current_weather(nx, ny, api_key, current):
    # 실황은 매시 정시 기준 자료
    base_time = current.replace(
        minute=0,
        second=0,
        microsecond=0
    )

    # 현재 시각이 10분 이전이면 직전 시간 자료 활용
    if current.minute < 10:
        base_time -= timedelta(hours=1)

    params = {
        "base_date": base_time.strftime("%Y%m%d"),
        "base_time": base_time.strftime("%H00"),
        "nx": nx,
        "ny": ny,
    }

    items = api_request(
        "getUltraSrtNcst",
        params,
        api_key
    )

    result = {}

    for item in items:
        result[item["category"]] = item["obsrValue"]

    return result


# -----------------------------
# 단기예보 가져오기
# -----------------------------
def get_forecast(nx, ny, api_key, current):
    candidates = forecast_base_times(current)

    last_error = None

    for base_time in candidates:
        params = {
            "base_date": base_time.strftime("%Y%m%d"),
            "base_time": base_time.strftime("%H00"),
            "nx": nx,
            "ny": ny,
        }

        try:
            items = api_request(
                "getVilageFcst",
                params,
                api_key
            )

            if items:
                return items

        except Exception as e:
            last_error = e

    raise Exception(
        f"예보 데이터를 가져오지 못했습니다. "
        f"마지막 오류: {last_error}"
    )


# -----------------------------
# 데이터 정리
# -----------------------------
def make_forecast_dataframe(items):
    rows = []

    for item in items:
        rows.append({
            "date": item["fcstDate"],
            "time": item["fcstTime"],
            "category": item["category"],
            "value": item["fcstValue"]
        })

    df = pd.DataFrame(rows)

    if df.empty:
        return df

    df = df.drop_duplicates(
        subset=["date", "time", "category"],
        keep="last"
    )

    df["datetime"] = pd.to_datetime(
        df["date"] + df["time"],
        format="%Y%m%d%H%M"
    )

    return df


# -----------------------------
# 시간별 데이터 정리
# -----------------------------
def get_time_weather(df, target_datetime):
    if df.empty:
        return None

    target_date = target_datetime.strftime("%Y%m%d")

    day_data = df[df["date"] == target_date]

    if day_data.empty:
        return None

    temp_data = day_data[
        day_data["category"] == "TMP"
    ]

    if temp_data.empty:
        return None

    # 목표 시간에 가장 가까운 예보 시간 선택
    target_time = target_datetime.strftime("%H%M")

    temp_data = temp_data.copy()

    temp_data["distance"] = temp_data["time"].apply(
        lambda t: abs(
            int(t[:2]) * 60 + int(t[2:])
            - int(target_time[:2]) * 60
            - int(target_time[2:])
        )
    )

    selected_time = temp_data.sort_values(
        "distance"
    ).iloc[0]["time"]

    selected = day_data[
        day_data["time"] == selected_time
    ]

    result = {}

    for category in [
        "TMP", "SKY", "PTY", "POP", "REH", "WSD"
    ]:
        values = selected[
            selected["category"] == category
        ]["value"]

        if not values.empty:
            result[category] = values.iloc[0]

    result["selected_time"] = selected_time

    return result


# -----------------------------
# 최고 / 최저 기온
# -----------------------------
def get_daily_high_low(df, date_str):
    day_data = df[df["date"] == date_str]

    tmx_values = day_data[
        day_data["category"] == "TMX"
    ]["value"]

    tmn_values = day_data[
        day_data["category"] == "TMN"
    ]["value"]

    # TMX / TMN 발표가 없을 경우 TMP 자료로 대체
    tmp_values = day_data[
        day_data["category"] == "TMP"
    ]["value"]

    high = None
    low = None

    if not tmx_values.empty:
        high = tmx_values.iloc[0]

    if not tmn_values.empty:
        low = tmn_values.iloc[0]

    if tmp_values.empty:
        return high, low

    numeric_temps = pd.to_numeric(
        tmp_values,
        errors="coerce"
    ).dropna()

    if high is None and not numeric_temps.empty:
        high = numeric_temps.max()

    if low is None and not numeric_temps.empty:
        low = numeric_temps.min()

    return high, low


# -----------------------------
# 강수확률 / 우산 추천
# -----------------------------
def umbrella_recommendation(pop, pty):
    if pop is None:
        return "강수확률 정보 없음"

    pop = int(float(pop))
    pty = str(pty)

    if pty != "0" or pop >= 60:
        return "☔ 우산 챙기기를 추천해요!"

    elif pop >= 30:
        return "🌂 작은 우산을 챙기면 좋아요."

    return "☀️ 우산 없이 외출하기 괜찮을 가능성이 높아요."


# -----------------------------
# 화면 입력
# -----------------------------
st.sidebar.header("📍 지역 선택")

city = st.sidebar.selectbox(
    "날씨를 확인할 지역",
    list(CITIES.keys())
)

nx, ny = CITIES[city]

st.sidebar.caption(
    "기상청 예보 격자 좌표를 이용합니다."
)

# -----------------------------
# API 키 확인
# -----------------------------
try:
    api_key = st.secrets["KMA_API"]

except Exception:
    st.error(
        "API 키를 찾을 수 없습니다. "
        "Streamlit Cloud Settings → Secrets에서 "
        "KMA_API를 설정해주세요."
    )
    st.stop()


# -----------------------------
# 날씨 데이터 조회
# -----------------------------
with st.spinner("🌤️ 날씨 정보를 불러오는 중입니다..."):
    try:
        current_weather = get_current_weather(
            nx, ny, api_key, now
        )

        forecast_items = get_forecast(
            nx, ny, api_key, now
        )

        forecast_df = make_forecast_dataframe(
            forecast_items
        )

    except Exception as e:
        st.error(
            "날씨 데이터를 가져오는 중 오류가 발생했습니다."
        )
        st.error(str(e))
        st.info(
            "API 키, API 신청 상태, API 호출 제한을 확인해주세요."
        )
        st.stop()


# -----------------------------
# 오늘의 현재 기온
# -----------------------------
st.divider()

st.subheader(f"📍 {city}의 현재 날씨")

current_temp = current_weather.get("T1H")
current_rain = current_weather.get("RN1", "0")
current_humidity = current_weather.get("REH", "-")
current_wind = current_weather.get("WSD", "-")

# 현재 날씨 상태를 단기예보의 가장 가까운 시간으로 참고
today_weather = get_time_weather(
    forecast_df,
    now.replace(
        minute=0,
        second=0,
        microsecond=0
    )
)

current_sky = (
    today_weather.get("SKY", "3")
    if today_weather else "3"
)

current_pty = (
    today_weather.get("PTY", "0")
    if today_weather else "0"
)

current_icon = weather_icon(
    current_sky,
    current_pty
)

current_text = weather_text(
    current_sky,
    current_pty
)

today_str = now.strftime("%Y%m%d")

today_high, today_low = get_daily_high_low(
    forecast_df,
    today_str
)

# -----------------------------
# 현재 날씨 카드
# -----------------------------
col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        label="현재 기온",
        value=f"{current_temp}℃",
        delta=current_text
    )

with col2:
    st.metric(
        label="오늘 최고기온",
        value=f"{today_high}℃"
        if today_high is not None
        else "정보 없음"
    )

with col3:
    st.metric(
        label="오늘 최저기온",
        value=f"{today_low}℃"
        if today_low is not None
        else "정보 없음"
    )

st.markdown(
    f"""
    <div style="
        text-align:center;
        padding:30px;
        background:linear-gradient(135deg,#dceeff,#ffffff);
        border-radius:20px;
        margin:10px 0;
    ">
        <div style="font-size:90px;">{current_icon}</div>
        <div style="font-size:22px;font-weight:bold;">
            {city} · {current_text}
        </div>
        <div style="font-size:18px;">
            습도 {current_humidity}% · 풍속 {current_wind}m/s
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

st.info(
    clothing_recommendation(
        current_temp,
        current_pty
    )
)

# -----------------------------
# 오늘부터 3일간 예보
# -----------------------------
st.divider()

st.header("📅 3일간 시간별 날씨 예보")

days = [
    now.date() + timedelta(days=i)
    for i in range(3)
]

target_hours = [
    ("아침", 6),
    ("정오", 12),
    ("저녁", 18),
]

all_forecasts = []

# -----------------------------
# 날짜별 카드
# -----------------------------
for day in days:
    day_str = day.strftime("%Y%m%d")
    day_label = day.strftime("%m월 %d일")

    high, low = get_daily_high_low(
        forecast_df,
        day_str
    )

    st.subheader(f"🗓️ {day_label}")

    cols = st.columns(3)

    day_forecasts = []

    for label, hour in target_hours:
        target_datetime = datetime(
            day.year,
            day.month,
            day.day,
            hour,
            tzinfo=KST
        )

        result = get_time_weather(
            forecast_df,
            target_datetime
        )

        day_forecasts.append(
            (label, hour, result)
        )

    for col, (label, hour, result) in zip(
        cols, day_forecasts
    ):
        with col:
            if result:
                temp = result.get("TMP", "-")
                sky = result.get("SKY", "3")
                pty = result.get("PTY", "0")
                pop = result.get("POP", "0")

                icon = weather_icon(
                    sky,
                    pty
                )

                description = weather_text(
                    sky,
                    pty
                )

                st.markdown(
                    f"""
                    <div style="
                        text-align:center;
                        border:1px solid #dddddd;
                        border-radius:18px;
                        padding:20px;
                    ">
                        <div style="font-size:20px;">
                            {label} ({hour:02d}시
                        </div>
                        <div style="font-size:55px;">
                            {icon}
                        </div>
                        <div style="font-size:30px;font-weight:bold;">
                            {temp}℃
                        </div>
                        <div>{description}</div>
                        <div>🌧️ 강수확률 {pop}%</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                st.caption(
                    clothing_recommendation(
                        temp, pty
                    )
                )

                st.caption(
                    umbrella_recommendation(
                        pop, pty
                    )
                )

                all_forecasts.append({
                    "날짜": day_label,
                    "시간대": label,
                    "기준 시간": (
                        result.get("selected_time", "")[:2]
                        + "시"
                    ),
                    "기온(℃)": temp,
                    "날씨": description,
                    "강수확률(%)": pop,
                    "습도(%)": result.get("REH", "-"),
                    "풍속(m/s)": result.get("WSD", "-"),
                    "옷차림": clothing_recommendation(
                        temp, pty
                    ),
                    "우산": umbrella_recommendation(
                        pop, pty
                    ),
                })

            else:
                st.warning(
                    f"{label} 예보 정보가 없습니다."
                )

    st.markdown(
        f"**🌡️ 최고 {high}℃ / 최저 {low}℃**"
        if high is not None and low is not None
        else "**🌡️ 최고·최저기온 정보 없음**"
    )

    st.divider()


# -----------------------------
# 표 형식
# -----------------------------
st.header("📊 3일간 날씨 예보표")

if all_forecasts:
    table_df = pd.DataFrame(all_forecasts)

    st.dataframe(
        table_df,
        use_container_width=True,
        hide_index=True
    )

else:
    st.warning(
        "표에 표시할 예보 데이터가 없습니다."
    )


# -----------------------------
# 출처
# -----------------------------
st.divider()

st.caption(
    "본 서비스는 기상청 공공데이터포털 단기예보 및 "
    "초단기실황 API를 활용합니다."
)

st.caption(
    "예보 데이터는 발표 시점 및 지역에 따라 "
    "일부 시간대가 제공되지 않을 수 있습니다."
)

st.caption(
    "날씨 데이터 출처: 기상청"
)
