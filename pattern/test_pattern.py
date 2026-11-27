import pandas as pd
import json
import os

# 우리가 완성한 피부 패턴 분석 함수 불러오기
from analyze_pattern import analyze_pattern

# 데이터 폴더 경로 설정
data_dir = os.path.join(
    os.path.dirname(__file__), "..", "data"
)

# 정답표 불러오기
answer_path = os.path.join(data_dir, "answer_key.json")

with open(answer_path, "r", encoding="utf-8") as f:
    answer_key = json.load(f)

# 테스트 결과 저장용 리스트
test_results = []

# 성공한 시나리오 개수
success_count = 0

# 팀 공통 JSON 키
required_keys = {
    "bad_days",
    "suspect_products",
    "sensitive_weather",
    "evidence"
}

# 시나리오 이름
scenario_names = {
    "S1": "제품 트러블형",
    "S2": "건조 민감형",
    "S3": "자외선 민감형",
    "S4": "미세먼지 민감형",
    "S5": "성분 공통형"
}

# ==========================================
# 시나리오 5개 자동 테스트
# ==========================================

for scenario in ["S1", "S2", "S3", "S4", "S5"]:

    # CSV 파일 경로
    csv_path = os.path.join(
        data_dir, f"scenario_{scenario}.csv"
    )

    # 분석 함수 실행
    result = analyze_pattern(csv_path)

    # 정답 가져오기
    answer = answer_key[scenario]

    # 제품 정답 비교
    product_match = (
        set(result["suspect_products"])
        == set(answer["suspect_products"])
    )

    # 날씨 정답 비교
    weather_match = (
        set(result["sensitive_weather"])
        == set(answer["sensitive_weather"])
    )

    # JSON 형식 확인
    format_match = set(result.keys()) == required_keys

    # 분석 근거 확인
    evidence_match = len(result["evidence"]) > 0

    # 모든 조건이 맞으면 성공
    passed = (
        product_match
        and weather_match
        and format_match
        and evidence_match
    )

    if passed:
        success_count += 1

    # 시나리오별 결과 출력
    print(f"\n===== {scenario} =====")
    print("시나리오:", scenario_names[scenario])
    print("정답 제품:", answer["suspect_products"])
    print("분석 제품:", result["suspect_products"])
    print("정답 날씨:", answer["sensitive_weather"])
    print("분석 날씨:", result["sensitive_weather"])
    print("제품 일치:", product_match)
    print("날씨 일치:", weather_match)
    print("JSON 형식 일치:", format_match)
    print("분석 근거 존재:", evidence_match)
    print("최종 결과:", "PASS" if passed else "FAIL")

    # 결과표에 저장할 데이터
    test_results.append({
        "scenario_id": scenario,
        "scenario_name": scenario_names[scenario],
        "expected_products": " | ".join(answer["suspect_products"]),
        "predicted_products": " | ".join(result["suspect_products"]),
        "expected_weather": " | ".join(answer["sensitive_weather"]),
        "predicted_weather": " | ".join(result["sensitive_weather"]),
        "product_match": product_match,
        "weather_match": weather_match,
        "format_match": format_match,
        "evidence_match": evidence_match,
        "result": "PASS" if passed else "FAIL"
    })

# ==========================================
# 최종 테스트 결과
# ==========================================

total_count = len(test_results)

accuracy = success_count / total_count * 100

print("\n===== 최종 테스트 결과 =====")
print("전체 시나리오:", total_count)
print("성공 시나리오:", success_count)
print(f"가상 시나리오 정답 일치율: {accuracy:.1f}%")

# 팀 성공 기준 확인
if success_count >= 4:
    print("프로젝트 성공 기준 달성!")
else:
    print("프로젝트 성공 기준 미달")

# ==========================================
# 테스트 결과 CSV 파일 저장
# ==========================================

result_df = pd.DataFrame(test_results)

save_path = os.path.join(data_dir, "test_results.csv")

result_df.to_csv(
    save_path,
    index=False,
    encoding="utf-8-sig"
)

print("test_results.csv 저장 완료!")