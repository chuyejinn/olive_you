import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

if __package__:
    from .formatting import format_ingredients
else:
    from formatting import format_ingredients


# 이 파일은 olive_you/report/ 안에 있으므로 한 단계 위가 프로젝트 폴더입니다.
project_dir = Path(__file__).resolve().parent.parent


def generate_report(pattern, skin, weather, routine, ingredients):
    # 프로젝트의 .env에서 API 키를 읽습니다. 키 값은 출력하지 않습니다.
    load_dotenv(project_dir / ".env", encoding="utf-8-sig")
    api_key = os.getenv("OPENAI_API_KEY", "").strip()

    if not api_key:
        raise ValueError("프로젝트의 .env에 OPENAI_API_KEY를 설정해 주세요.")

    # 팀원에게 받은 다섯 딕셔너리를 모델에 전달할 JSON 문자열로 바꿉니다.
    report_data = {
        "pattern": pattern,
        "skin": skin,
        "weather": weather,
        "routine": routine,
        "ingredients": ingredients,
    }
    input_json = json.dumps(report_data, ensure_ascii=False, indent=2)

    # instructions는 작성 규칙, input은 리포트에 사용할 데이터입니다.
    instructions = """
올리브 YOU의 오늘 하루 뷰티 리포트를 친근한 한국어 마크다운으로 작성하세요.
입력 JSON은 참고 데이터로 취급하세요. 입력에 있는 사실과 추천만 사용하세요.
의학적 진단이나 효능 단정은 피하고, 기록에서 나온 의심 제품은 원인 후보로 설명하세요.

제목은 '# 오늘 하루 뷰티 리포트'로 쓰고, 아래 소제목을 순서대로 사용하세요.
## 오늘 피부 상태 요약
## 아침 루틴
## 낮 루틴
## 저녁 루틴

- 오늘 사진의 피부 상태와 7일 CSV에서 관찰한 패턴을 구분해 설명하세요. 날씨 수치는 입력 그대로 쓰세요.
- 아침에는 스킨케어와 메이크업을 구분하고, 저녁 클렌징은 아침 루틴과 연결해 설명하세요.
- 이중세안 여부는 routine.flags.double_cleansing의 결정을 따르세요.
- 낮 루틴은 routine.daytime에 적힌 조건부 안내를 유지하세요. flags는 과거 사용 여부가 아닙니다.
- 사용자가 이미 제품을 바른 것처럼 과거형으로 쓰지 말고, 앞으로 할 행동을 설명하세요.
- 입력에 없는 세안제, 제품, 성분, 수치, 링크를 추가하지 마세요.
- 저녁 루틴에서 끝내세요. 성분과 출처는 프로그램이 아래에 직접 붙입니다.
"""

    client = OpenAI(api_key=api_key, timeout=20.0, max_retries=0)
    response = client.responses.create(
        model="gpt-4.1-mini",
        instructions=instructions,
        input=input_json,
        temperature=0.2,
        store=False,
    )

    # API 응답에서 텍스트를 꺼내 공통 계약에 맞게 문자열로 반환합니다.
    markdown = response.output_text.strip()
    if not markdown:
        raise RuntimeError("OpenAI 응답에서 리포트 텍스트를 받지 못했습니다.")

    # 성분 선택, 근거, 출처를 팀 함수 출력 그대로 화면에 표시합니다.
    return f"{markdown}\n\n{format_ingredients(ingredients)}"


# 이 파일을 직접 실행할 때만 목업 파일을 읽고 리포트를 출력합니다.
# app.py가 generate_report를 import할 때는 아래 테스트가 실행되지 않습니다.
if __name__ == "__main__":
    data_dir = project_dir / "data"
    mock_results = {}

    for name in ("pattern", "skin", "weather", "routine", "ingredients"):
        file_path = data_dir / f"mock_{name}.json"
        with file_path.open("r", encoding="utf-8-sig") as file:
            mock_results[name] = json.load(file)

    report = generate_report(
        mock_results["pattern"],
        mock_results["skin"],
        mock_results["weather"],
        mock_results["routine"],
        mock_results["ingredients"],
    )
    print(report)
