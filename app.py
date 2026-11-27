from pathlib import Path

import gradio as gr
import pandas as pd
from matplotlib.figure import Figure

from pipeline import run_pipeline


DATA_DIR = Path(__file__).resolve().parent / "data"
APP_CSS = """
#olive-page {max-width: 1180px; margin: 0 auto; padding: 1rem 0.75rem 2rem;}
#olive-header {border-left: 5px solid #627537; padding: 0.35rem 1rem; margin-bottom: 0.7rem;}
#olive-header h1 {margin: 0; font-size: clamp(2rem, 5vw, 3.2rem); letter-spacing: -0.045em;}
#olive-inputs, #olive-report {border: 1px solid var(--border-color-primary); border-radius: 16px; padding: 1rem;}
#olive-status {padding: 0.25rem 0.6rem;}
#olive-generate {background: #45592a; color: #fff; border-color: #45592a; font-weight: 650;}
#olive-generate:hover {background: #35451f;}
"""

# 팀 저장소에 있는 시나리오 CSV를 드롭다운에 표시합니다.
SCENARIOS = {
    csv_path.stem: csv_path
    for csv_path in sorted(DATA_DIR.glob("scenario_*.csv"))
}

# CSV의 컬럼 이름과 그래프 범례에 보여줄 이름을 연결합니다.
SKIN_LABELS = {
    "redness": "Redness",
    "oiliness": "Oiliness",
    "texture": "Texture",
    "pores": "Pores",
    "blemishes": "Blemishes",
    "hydration": "Hydration",
    "pigment": "Pigment",
}


def make_skin_chart(csv_path):
    # CSV를 읽고 그래프에 필요한 날짜와 피부 지표가 있는지 확인합니다.
    records = pd.read_csv(csv_path, encoding="utf-8-sig")
    required_columns = {"date", *SKIN_LABELS}
    missing = required_columns - set(records.columns)
    if missing:
        missing_text = ", ".join(sorted(missing))
        raise ValueError(f"CSV에 필요한 컬럼이 없어요. 누락 항목은 {missing_text}입니다.")

    # 날짜 순서로 정렬하고, 7일치 점수가 0~1 사이인지 확인합니다.
    records["date"] = pd.to_datetime(records["date"], errors="coerce")
    if len(records) != 7 or records["date"].isna().any():
        raise ValueError("유효한 날짜가 있는 7일치 기록을 넣어 주세요.")
    if records["date"].dt.normalize().duplicated().any():
        raise ValueError("하루에 한 줄씩 기록해 주세요. 중복된 날짜가 있어요.")

    records = records.sort_values("date")
    scores = records[list(SKIN_LABELS)].apply(pd.to_numeric, errors="coerce")
    if not (scores.ge(0) & scores.le(1)).all().all():
        raise ValueError("피부 지표 7개는 모두 0~1 사이 숫자여야 해요.")

    # 각 지표의 7일 변화를 선 그래프로 그립니다.
    figure = Figure(figsize=(10, 4), layout="constrained")
    axes = figure.subplots()
    dates = records["date"].dt.strftime("%m-%d")

    colors = ("#a9425d", "#a36823", "#53792e", "#417282", "#6c54a0", "#167a6d", "#58564e")
    for (column, label), color in zip(SKIN_LABELS.items(), colors):
        axes.plot(dates, scores[column], color=color, marker="o", linewidth=1.8, label=label)

    axes.set(xlabel="Date", ylabel="Skin score", ylim=(0, 1))
    axes.grid(axis="y", alpha=0.25)
    axes.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.20))
    return figure


def create_report(scenario, uploaded_csv, image_path, location):
    # 직접 올린 CSV가 있으면 그 파일을 사용합니다.
    csv_path = Path(uploaded_csv) if uploaded_csv else SCENARIOS.get(scenario)
    location = (location or "").strip()

    if csv_path is None or not image_path or not location:
        raise gr.Error("시나리오 또는 CSV, 얼굴 사진, 위치를 모두 입력해 주세요.")

    # CSV에 문제가 있으면 API를 호출하기 전에 화면에 안내합니다.
    try:
        chart = make_skin_chart(csv_path)
    except (OSError, ValueError) as error:
        raise gr.Error(f"CSV를 확인해 주세요. {error}") from error

    # 앞에서 검증한 통합 함수를 호출하고, 그 결과를 화면에 전달합니다.
    report, status = run_pipeline(str(csv_path), image_path, location)
    return status, report, chart


with gr.Blocks(title="올리브 YOU") as demo:
    with gr.Column(elem_id="olive-page"):
        gr.Markdown(
            "# 올리브 YOU\n7일 기록과 오늘 사진으로 내 피부 루틴을 확인하세요.",
            elem_id="olive-header",
        )
        with gr.Row():
            with gr.Column(scale=4, min_width=280, elem_id="olive-inputs"):
                scenario_input = gr.Dropdown(
                    choices=list(SCENARIOS),
                    value=next(iter(SCENARIOS), None),
                    label="시연용 시나리오",
                )
                csv_input = gr.File(
                    label="직접 올릴 7일 로그 CSV",
                    file_types=[".csv"],
                    type="filepath",
                )
                image_input = gr.Image(
                    label="오늘 얼굴 사진",
                    sources=["upload"],
                    type="filepath",
                    height=240,
                )
                location_input = gr.Textbox(label="오늘 위치", placeholder="서울 강남")
                report_button = gr.Button(
                    "오늘의 리포트 만들기", variant="primary", elem_id="olive-generate"
                )

            with gr.Column(scale=7, min_width=340, elem_id="olive-report"):
                status_output = gr.Markdown(elem_id="olive-status")
                report_output = gr.Markdown("사진과 위치를 입력하면 이곳에 리포트가 나와요.")
                chart_output = gr.Plot(label="7일 피부 지표 변화")

    # 함수의 반환 순서와 화면의 출력 순서를 맞춥니다.
    report_button.click(
        fn=create_report,
        inputs=[scenario_input, csv_input, image_input, location_input],
        outputs=[status_output, report_output, chart_output],
    )


if __name__ == "__main__":
    # Gradio를 내 컴퓨터에서 실행합니다.
    demo.launch(share=False, theme=gr.themes.Soft(primary_hue="lime"), css=APP_CSS)
