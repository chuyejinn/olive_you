
from routine import decide_routine

# 기본 피부 분석 목업 데이터
skin = {
    "scores": {
        "redness": 0.3,
        "oiliness": 0.3,
        "texture": 0.3,
        "pores": 0.3,
        "blemishes": 0.3,
        "hydration": 0.7,
        "pigment": 0.3
    },
    "regions": {
        "forehead": {},
        "nose": {},
        "cheeks": {},
        "chin": {}
    },
    "symptoms": []
}

# 기본 개인 패턴 목업 데이터
pattern = {
    "bad_days": [],
    "suspect_products": [],
    "sensitive_weather": [],
    "evidence": []
}

# 테스트 조건 및 예상 결과
# 순서: 이름, 기온, 습도, UV, PM10, 예상 flags
# flags 순서: 미스트, 선크림 강화, 이중세안
test_cases = [
    ("일반 날씨", 20, 50, 3, 30, [False, False, False]),
    ("건조한 날", 20, 28, 3, 30, [True, False, False]),
    ("자외선 높은 날", 20, 50, 7, 30, [False, True, True]),
    ("미세먼지 많은 날", 20, 50, 3, 90, [False, False, True]),
    ("추운 날", 3, 50, 3, 30, [False, False, False]),
    ("건조 + 높은 UV", 20, 28, 7, 30, [True, True, True]),
    ("건조 + 미세먼지", 20, 28, 3, 90, [True, False, True]),
    ("높은 UV + 미세먼지", 20, 50, 7, 90, [False, True, True]),
    ("모든 악조건", 3, 28, 7, 90, [True, True, True]),
    ("기준 경계값", 5, 35, 6, 81, [False, True, True])
]

# 성공 및 실패 횟수 초기화
passed = 0
failed = 0

# 테스트 시나리오를 하나씩 실행
for i, case in enumerate(test_cases, start=1):

    # 테스트 데이터 분리
    name, temp, hum, uv, pm, expected = case

    # 팀 공통 날씨 딕셔너리 생성
    weather = {
        "location": "테스트 지역",
        "temperature": temp,
        "humidity": hum,
        "uv_index": uv,
        "pm10": pm,
        "pm2_5": 20
    }

    # 루틴 결정 함수 실행
    result = decide_routine(skin, weather, pattern)

    # 실제 flags 결과 가져오기
    actual = [
        result["flags"]["mist"],
        result["flags"]["reapply_sunscreen"],
        result["flags"]["double_cleansing"]
    ]

    # 예상 결과와 실제 결과 비교
    if actual == expected:
        print(f"[PASS] {i}. {name}")
        passed += 1

    else:
        print(f"[FAIL] {i}. {name}")
        print("예상 결과:", expected)
        print("실제 결과:", actual)
        failed += 1

# 전체 테스트 결과 출력
print("-" * 40)
print(f"전체 테스트: {len(test_cases)}개")
print(f"성공: {passed}개")
print(f"실패: {failed}개")
print(f"성공률: {passed / len(test_cases) * 100:.0f}%")
