import json
from importlib import import_module
from pathlib import Path

from dotenv import load_dotenv

from report.formatting import format_fallback


PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"


def _run_with_mock(label, mock_name, module_name, function_name, *args, statuses):
    # 모듈 불러오기와 함수 실행을 함께 처리해, 한 단계만 실패해도 계속합니다.
    try:
        function = getattr(import_module(module_name), function_name)
        result = function(*args)
    except Exception as error:
        mock_path = DATA_DIR / f"mock_{mock_name}.json"
        with mock_path.open(encoding="utf-8-sig") as file:
            result = json.load(file)

        # 화면에는 오류 종류만 표시해 요청 상세 정보가 노출되지 않게 합니다.
        statuses.append(f"- {label} · 목업 사용 ({type(error).__name__})")
    else:
        statuses.append(f"- {label} · 실행 완료")

    return result


def run_pipeline_details(csv, image, location):
    # 팀 함수가 API 키를 사용할 수 있게 프로젝트의 .env를 먼저 읽습니다.
    load_dotenv(PROJECT_DIR / ".env", encoding="utf-8-sig")

    statuses = []

    # 각 함수의 인수는 팀 공통 계약에 맞춰 전달합니다.
    pattern = _run_with_mock(
        "7일 패턴 분석", "pattern", "pattern.analyze_pattern", "analyze_pattern",
        csv, statuses=statuses,
    )
    skin = _run_with_mock(
        "피부 분석", "skin", "skin.skin_analysis", "analyze_skin", image, statuses=statuses,
    )
    weather = _run_with_mock(
        "날씨 조회", "weather", "skin.weather", "get_weather", location, statuses=statuses,
    )
    ingredients = _run_with_mock(
        "성분 추천", "ingredients", "ingredient.recommend", "recommend_ingredients", pattern, skin,
        statuses=statuses,
    )
    routine = _run_with_mock(
        "루틴 결정", "routine", "skin.routine", "decide_routine", skin, weather, pattern,
        statuses=statuses,
    )

    # 리포트 API가 실패하면 이미 결정된 루틴으로 간단한 마크다운을 만듭니다.
    try:
        from report.generate_report import generate_report

        report = generate_report(pattern, skin, weather, routine, ingredients)
    except Exception as error:
        statuses.append(f"- 리포트 생성 · 간단 요약 사용 ({type(error).__name__})")
        report = format_fallback(pattern, skin, weather, routine, ingredients)
    else:
        statuses.append("- 리포트 생성 · 실행 완료")

    # 앞 단계의 목업은 이후 함수의 판단에도 영향을 줄 수 있습니다.
    mocked_stages = [status[2:].split(" · ")[0] for status in statuses if "목업 사용" in status]
    if mocked_stages:
        statuses.insert(0, "**일부 결과에 예시 데이터가 사용됐어요.**")

    # 단계별 실행 상태는 사용자 화면이 아니라 터미널에만 출력합니다(시연 중 점검용).
    print("[OLIVE YOU] 파이프라인 실행 상태")
    for status in statuses:
        print(" ", status)

    # 팀 UI의 각 카드에도 같은 분석 결과를 전달합니다.
    return {
        "report": report,
        "status": "\n".join(statuses),
        "pattern": pattern,
        "skin": skin,
        "weather": weather,
        "ingredients": ingredients,
        "routine": routine,
        "mocked_stages": mocked_stages,
    }


def run_pipeline(csv, image, location):
    # 기존 호출자가 사용하는 두 항목 반환 형식을 유지합니다.
    result = run_pipeline_details(csv, image, location)
    return result["report"], result["status"]
