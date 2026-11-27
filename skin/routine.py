
import json


def decide_routine(skin, weather, pattern):

    # 피부 증상 가져오기
    symptoms = skin["symptoms"]

    # 날씨 정보 가져오기
    temperature = weather["temperature"]
    humidity = weather["humidity"]
    uv_index = weather["uv_index"]
    pm10 = weather["pm10"]

    # 개인에게 민감한 날씨 조건 가져오기
    sensitive_weather = pattern["sensitive_weather"]

    # ==========================================
    # 1. 기본 루틴 설정
    # ==========================================
    morning = [
        "약산성 클렌저로 가볍게 세안"
    ]

    daytime = []

    evening = []

    # 루틴 실행 여부를 저장하는 딕셔너리
    flags = {
        "mist": False,
        "reapply_sunscreen": False,
        "double_cleansing": False
    }

    # 루틴을 추천한 이유를 저장할 리스트
    reasons = []

    # ==========================================
    # 2. 날씨 조건 판단 (팀 공통 기준)
    # ==========================================
    low_humidity = humidity < 35
    high_uv = uv_index >= 6
    high_pm = pm10 >= 81
    cold = temperature < 5

    # ==========================================
    # 3. 피부 상태 및 날씨 기반 보습 결정
    # ==========================================
    if "유분 많음" in symptoms:
        morning.append("가벼운 수분 제품 사용")
        reasons.append("유분이 많은 피부 상태로 추정됨")

    elif low_humidity or cold or "건조함" in symptoms:
        morning.append("보습 크림으로 보습 강화")

    else:
        morning.append("기본 수분 크림 사용")

    # 건조한 환경
    if low_humidity:
        daytime.append("필요시 보습 미스트 사용")
        flags["mist"] = True
        reasons.append(f"습도 {humidity}%로 건조한 환경")

    # 추운 환경
    if cold:
        reasons.append(f"기온 {temperature}℃로 보습 관리 필요")

    # 건조한 피부
    if "건조함" in symptoms:
        reasons.append("피부 분석에서 수분 지표가 낮게 나타남")

    # 붉은기
    if "붉은기" in symptoms:
        morning.append("저자극 진정 제품 사용")
        reasons.append("피부 분석에서 붉은기 특징이 나타남")

    # 거친 피부결
    if "거친 피부결" in symptoms:
        morning.append("피부 장벽 보호 및 보습 케어")
        reasons.append("거친 피부결 특징이 나타남")

    # 모공
    if "모공 두드러짐" in symptoms:
        morning.append("가벼운 제형의 제품 사용")
        reasons.append("모공 특징이 두드러짐")

    # 잡티 및 트러블
    if "잡티·트러블" in symptoms:
        morning.append("저자극 스킨케어 제품 사용")
        reasons.append("잡티 및 트러블 특징이 나타남")

    # ==========================================
    # 4. 자외선 및 메이크업 결정
    # ==========================================
    if high_uv or "색소침착" in symptoms:

        morning.append("SPF50+ 선크림 사용")
        daytime.append("야외 활동 시 2시간마다 선크림 덧바르기")

        flags["reapply_sunscreen"] = True
        flags["double_cleansing"] = True

        if high_uv:
            reasons.append(f"자외선 지수 {uv_index}로 높음")

        if "색소침착" in symptoms:
            reasons.append("색소 특징으로 자외선 차단 강화")

    else:
        morning.append("SPF30 이상 선크림 사용")
        daytime.append("야외 활동 시 선크림 덧바르기")

    # 유분이 많은 경우 지속력 있는 메이크업 추천
    if "유분 많음" in symptoms:
        morning.append("지속력 있는 베이스 메이크업")
        flags["double_cleansing"] = True

        reasons.append("지속력 베이스 사용에 따른 클렌징 연계")

    else:
        morning.append("가벼운 베이스 메이크업")

    # ==========================================
    # 5. 미세먼지 조건 판단
    # ==========================================
    if high_pm:
        flags["double_cleansing"] = True
        reasons.append(f"PM10 {pm10}㎍/㎥로 미세먼지 농도가 높음")

    # ==========================================
    # 6. 7일간의 개인 패턴 반영
    # ==========================================

    # 건조한 날에 민감한 개인 패턴
    if low_humidity and "low_humidity" in sensitive_weather:
        morning.append("보습 크림으로 수분 보호막 강화")
        daytime.append("피부 건조 상태 수시 확인")
        reasons.append("건조한 날 피부 상태가 악화되는 개인 패턴 있음")

    # 자외선에 민감한 개인 패턴
    if high_uv and "high_uv" in sensitive_weather:
        daytime.append("모자와 양산으로 추가 자외선 차단")
        reasons.append("자외선이 높은 날 민감한 개인 패턴 있음")

    # 미세먼지에 민감한 개인 패턴
    if high_pm and "high_pm" in sensitive_weather:
        daytime.append("불필요한 야외 활동 줄이기")
        reasons.append("미세먼지가 높은 날 민감한 개인 패턴 있음")

    # 추운 날에 민감한 개인 패턴
    if cold and "cold" in sensitive_weather:
        morning.append("외출 전 보습 크림 추가 사용")
        reasons.append("추운 날 피부 상태가 악화되는 개인 패턴 있음")

    # ==========================================
    # 7. 저녁 클렌징 루틴 결정
    # ==========================================
    if flags["double_cleansing"]:
        evening.append("클렌징 오일 또는 밤 → 폼 이중세안")
        reasons.append("아침 추천 제품 또는 미세먼지 조건에 따른 클렌징 연계")

    else:
        evening.append("메이크업과 선크림을 부드럽게 제거하는 세안")

    # 미세먼지가 높거나 붉은기가 있으면 진정 케어
    if high_pm or "붉은기" in symptoms:
        evening.append("저자극 진정 크림 사용")

    # 저녁 보습 관리
    evening.append("보습 크림으로 피부 수분 관리")

    # 별도의 위험 조건이 없는 경우
    if not reasons:
        reasons.append("특별한 관리 강화 조건이 없어 기본 루틴 추천")

    # ==========================================
    # 8. 팀 공통 JSON 형식으로 반환
    # ==========================================
    return {
        "morning": morning,
        "daytime": daytime,
        "evening": evening,
        "flags": flags,
        "reasons": reasons
    }


# ==========================================
# 9. 목업 데이터를 이용한 실행 테스트
# ==========================================
if __name__ == "__main__":

    # 가상의 피부 분석 결과
    skin = {
        "scores": {
            "redness": 0.62,
            "oiliness": 0.40,
            "texture": 0.35,
            "pores": 0.50,
            "blemishes": 0.30,
            "hydration": 0.35,
            "pigment": 0.20
        },
        "regions": {
            "forehead": {},
            "nose": {},
            "cheeks": {},
            "chin": {}
        },
        "symptoms": ["붉은기", "건조함"]
    }

    # 가상의 날씨 조회 결과
    weather = {
        "location": "서울 강남",
        "temperature": 3.1,
        "humidity": 28,
        "uv_index": 7.0,
        "pm10": 90,
        "pm2_5": 40
    }

    # 가상의 7일 개인 패턴 분석 결과
    pattern = {
        "bad_days": ["2026-11-20", "2026-11-23"],
        "suspect_products": ["제품B"],
        "sensitive_weather": ["low_humidity"],
        "evidence": [
            "건조한 날 피부 상태가 악화되는 경향이 나타남"
        ]
    }

    # 루틴 결정 함수 호출
    routine = decide_routine(skin, weather, pattern)

    # 결과 출력
    print(json.dumps(routine, indent=4, ensure_ascii=False))
