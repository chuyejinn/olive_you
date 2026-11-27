
import requests
import json
from openai import OpenAI
from dotenv import load_dotenv

# .env 파일에서 API 키 불러오기
load_dotenv()


# ==========================================
# 1. Open-Meteo 날씨 및 대기질 조회
# ==========================================
def fetch_weather(lat, lon):

    # 날씨 API 주소
    weather_url = "https://api.open-meteo.com/v1/forecast"

    # 날씨 API에 전달할 요청 조건
    weather_params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m",
        "daily": "uv_index_max",
        "timezone": "Asia/Seoul",
        "forecast_days": 1
    }

    # 날씨 API 호출
    weather_response = requests.get(
        weather_url,
        params=weather_params,
        timeout=15
    )

    # API 요청 실패 시 오류 발생
    weather_response.raise_for_status()

    # JSON 응답을 딕셔너리로 변환
    weather_data = weather_response.json()

    # 대기질 API 주소
    air_url = "https://air-quality-api.open-meteo.com/v1/air-quality"

    # 대기질 API에 전달할 요청 조건
    air_params = {
        "latitude": lat,
        "longitude": lon,
        "current": "pm10,pm2_5",
        "timezone": "Asia/Seoul"
    }

    # 대기질 API 호출
    air_response = requests.get(
        air_url,
        params=air_params,
        timeout=15
    )

    # API 요청 실패 시 오류 발생
    air_response.raise_for_status()

    # JSON 응답을 딕셔너리로 변환
    air_data = air_response.json()

    # 필요한 날씨 및 대기질 정보 반환
    return {
        "temperature": weather_data["current"]["temperature_2m"],
        "humidity": weather_data["current"]["relative_humidity_2m"],
        "uv_index": weather_data["daily"]["uv_index_max"][0],
        "pm10": air_data["current"]["pm10"],
        "pm2_5": air_data["current"]["pm2_5"]
    }


# ==========================================
# 2. LLM에게 제공할 도구 정의
# ==========================================
tools = [
    {
        "type": "function",
        "name": "fetch_weather",
        "description": "위도와 경도를 이용하여 날씨와 대기질을 조회한다.",
        "parameters": {
            "type": "object",
            "properties": {
                "lat": {
                    "type": "number",
                    "description": "지역의 위도"
                },
                "lon": {
                    "type": "number",
                    "description": "지역의 경도"
                }
            },
            "required": ["lat", "lon"],
            "additionalProperties": False
        },
        "strict": True
    }
]


# ==========================================
# 3. Tool Calling을 이용한 지역별 날씨 조회
# ==========================================
def get_weather(location_text):

    # OpenAI API 클라이언트 생성
    client = OpenAI()

    # 모델에게 전달할 대화 메시지 생성
    messages = [
        {
            "role": "system",
            "content": "입력된 지역의 대표 위도와 경도를 추정하고 "
                       "fetch_weather 도구를 호출하세요."
        },
        {
            "role": "user",
            "content": location_text
        }
    ]

    # 모델에게 메시지와 사용할 도구 전달
    response = client.responses.create(
        model="gpt-4.1-mini",
        input=messages,
        tools=tools,
        tool_choice="required",
        parallel_tool_calls=False
    )

    # 모델의 응답에서 함수 호출 요청 확인
    for item in response.output:

        if item.type == "function_call":
            if item.name == "fetch_weather":

                # JSON 문자열을 파이썬 딕셔너리로 변환
                args = json.loads(item.arguments)

                # 모델이 추정한 위도와 경도 출력
                print("조회 좌표:", args)

                # 위도와 경도를 전달하여 날씨 조회 함수 실행
                weather = fetch_weather(**args)

                # 팀 공통 JSON 형식으로 결과 반환
                return {
                    "location": location_text,
                    **weather
                }

    # 함수 호출 요청이 없는 경우 오류 발생
    raise RuntimeError("날씨 조회 도구 호출 실패")


# ==========================================
# 4. 실행 테스트
# ==========================================
if __name__ == "__main__":

    # 사용자에게 지역명 입력받기
    location = input("지역을 입력하세요: ")

    # Tool Calling을 이용한 날씨 조회
    weather = get_weather(location)

    # 결과를 JSON 형식으로 출력
    print(json.dumps(weather, indent=4, ensure_ascii=False))
