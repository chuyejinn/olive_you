
import json
from pattern.analyze_pattern import analyze_pattern
from skin.routine import decide_routine


# JSON 파일을 읽어 딕셔너리로 변환하는 함수
def load_json(file_path):

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


# 피부 분석 목업 데이터 불러오기
skin = load_json("data/mock_skin.json")

# 날씨 조회 목업 데이터 불러오기
weather = load_json("data/mock_weather.json")

# 예상 루틴은 건조 민감형입니다. 같은 조건을 갖는 S2를 분석해 전달합니다.
pattern = analyze_pattern("data/scenario_S2.csv")

# 예상 루틴 결과 불러오기
expected = load_json("data/mock_routine.json")


# 세 가지 데이터를 전달하여 루틴 생성
routine = decide_routine(skin, weather, pattern)


# 생성된 루틴 결과 출력
print("===== 루틴 생성 결과 =====")
print(json.dumps(routine, indent=4, ensure_ascii=False))


# 개인 패턴이 정상적으로 반영되었는지 확인
personal_pattern = any(
    "개인 패턴" in reason
    for reason in routine["reasons"]
)

# 실제 결과와 예상 결과 비교
print("\n===== 통합 테스트 결과 =====")

if routine == expected:
    print("[PASS] 예상 루틴 결과와 일치")
else:
    print("[FAIL] 예상 루틴 결과와 불일치")

if personal_pattern:
    print("[PASS] 개인 패턴 정상 반영")
else:
    print("[FAIL] 개인 패턴 미반영")

if routine != expected or not personal_pattern:
    raise SystemExit(1)
