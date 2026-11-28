from pathlib import Path

import gradio as gr

from photo_demo import load_s6_photo_history, s6_csv_path
from pipeline import run_pipeline_details
from ui.components import (
    render_causes, render_greeting, render_header, render_pattern, render_routine,
    render_skin, render_weather, render_week,
)
from ui.live import render_live_chart, render_report_card, read_records, render_live_ingredients, render_product_cards


PROJECT_DIR = Path(__file__).resolve().parent
SCENARIOS = {path.stem: path for path in sorted((PROJECT_DIR / "data").glob("scenario_*.csv"))}
S6_CSV = s6_csv_path(PROJECT_DIR)
if S6_CSV is not None:
    SCENARIOS["scenario_S6"] = S6_CSV

PAGES = ("home", "report", "history", "cosmetics")
CSS = (PROJECT_DIR / "ui" / "style.css").read_text(encoding="utf-8")
THEME = gr.themes.Soft(primary_hue="teal", neutral_hue="gray").set(
    body_background_fill="#E9F1EF", body_background_fill_dark="#E9F1EF",
    body_text_color="#111111", body_text_color_dark="#111111",
    block_background_fill="#FFFFFF", block_background_fill_dark="#FFFFFF",
    block_border_color="#DDE9E5", block_border_color_dark="#DDE9E5",
    input_background_fill="#F8FCFB", input_background_fill_dark="#F8FCFB",
    button_primary_background_fill="#C8FF3D", button_primary_background_fill_dark="#C8FF3D",
    button_primary_text_color="#111111", button_primary_text_color_dark="#111111",
)


def show_page(target):
    # 팀 디자인의 하단 메뉴와 네 페이지를 함께 전환합니다.
    pages = [gr.update(visible=(page == target)) for page in PAGES]
    buttons = [
        gr.update(elem_classes=["nav-button", "active"] if page == target else ["nav-button"])
        for page in PAGES
    ]
    return (*pages, *buttons)


def create_report(scenario, uploaded_csv, image_path, location):
    # CSV를 직접 올리면 그 파일을 사용하고, 그 외에는 내장 시나리오를 읽습니다.
    csv_path = Path(uploaded_csv) if uploaded_csv else SCENARIOS.get(scenario)
    location = (location or "").strip()
    if csv_path is None or not image_path or not location:
        raise gr.Error("시나리오 또는 CSV, 오늘 얼굴 사진, 현재 지역을 입력해 주세요.")
    try:
        records = read_records(csv_path)
    except (OSError, ValueError, AttributeError) as error:
        raise gr.Error(f"7일 CSV를 확인해 주세요. {error}") from error

    # 리포트와 디자인 카드가 동일한 분석 결과를 사용하도록 한 번만 실행합니다.
    result = run_pipeline_details(str(csv_path), image_path, location)
    dates = records["date"].dt.strftime("%Y-%m-%d").tolist()
    week = render_week(result["pattern"], dates)
    ingredients = render_live_ingredients(result["ingredients"])
    product_history, cosmetics = render_product_cards(records)
    try:
        chart = render_live_chart(records, result["pattern"])
    except Exception as error:
        # 그래프만 실패해도 나머지 화면은 보이도록 하고, 원인은 터미널에 남깁니다.
        print(f"[OLIVE YOU] 7일 그래프 생성 실패: {type(error).__name__}: {error}")
        chart = empty_card("7일 그래프를 만들지 못했어요.")
    weather_label = "예시 날씨" if "날씨 조회" in result["mocked_stages"] else "조회한 날씨"
    weather = render_weather(result["weather"], source_label=weather_label)

    is_s6 = scenario == "scenario_S6" and not uploaded_csv
    photos, photo_summary = load_s6_photo_history(PROJECT_DIR) if is_s6 else ([], "")
    return (
        *show_page("report"), weather, week, result["status"],
        render_skin(result["skin"]), render_pattern(result["pattern"]),
        render_routine(result["routine"]), ingredients, render_report_card(result["report"], result["skin"], result["pattern"]),
        week, chart, render_causes(result["pattern"]), product_history,
        gr.update(value=photo_summary, visible=is_s6), gr.update(value=photos, visible=bool(photos)),
        cosmetics, ingredients,
    )


def report_view(markdown):
    # 루틴·성분은 위 카드에 이미 있으므로, 리포트 본문은 요약 중심으로 정리합니다.
    body = markdown.split("## 추천·주의 성분")[0]
    body = body.replace("자동 작성 대신 분석 결과를 요약했어요.", "")
    # 아침·낮·저녁 루틴은 위의 루틴 카드에 있으므로 피부 상태 요약까지만 보여줍니다.
    body = body.split("## 아침 루틴")[0]
    return body.strip()


def empty_card(message):
    # 분석 전에는 해당 UI 영역에 다음 행동을 안내합니다.
    return f'<section class="olive-card"><p class="muted">{message}</p></section>'


with gr.Blocks(title="OLIVE YOU", fill_width=True) as demo:
    gr.HTML(render_header(preview=False))

    with gr.Column(elem_classes=["page-content"]) as home_page:
        gr.HTML(render_greeting())
        home_weather = gr.HTML(empty_card("리포트를 생성하면 오늘의 피부 환경이 표시돼요."))
        with gr.Column(elem_classes=["input-card"]):
            gr.HTML('<div class="card-heading"><h2>오늘 얼굴 사진</h2></div><p class="muted">밝은 곳에서 정면으로 촬영해 주세요.</p>')
            image_input = gr.Image(label="사진 찍기 또는 업로드", sources=["upload", "webcam"], type="filepath", height=220)
            location_input = gr.Textbox(label="현재 지역", value="서울 강남", placeholder="지역을 입력해 주세요")
            scenario_input = gr.Dropdown(
                choices=[("S6 · 사진 기록" if name == "scenario_S6" else name.replace("scenario_", "시나리오 "), name) for name in SCENARIOS],
                value=next(iter(SCENARIOS), None), label="시연용 시나리오",
            )
            csv_input = gr.File(label="직접 올릴 7일 기록 CSV", file_types=[".csv"], type="filepath")
        home_week = gr.HTML()
        report_button = gr.Button("오늘 리포트 받기 →", elem_classes=["primary-button"])

    with gr.Column(visible=False, elem_classes=["page-content"]) as report_page:
        gr.HTML('<h1 class="page-heading">오늘의 뷰티 리포트</h1>')
        report_status = gr.Markdown(visible=False)  # 단계별 상태는 터미널에만 출력
        skin_card = gr.HTML()
        pattern_card = gr.HTML()
        routine_card = gr.HTML()
        report_ingredients = gr.HTML()
        report_output = gr.HTML()

    with gr.Column(visible=False, elem_classes=["page-content"]) as history_page:
        gr.HTML('<h1 class="page-heading">7일 기록</h1>')
        history_week = gr.HTML(empty_card("홈에서 7일 기록을 선택하고 리포트를 생성해 주세요."))
        chart_output = gr.HTML(empty_card("리포트를 생성하면 7일 피부 악화 그래프가 표시돼요."))
        photos_note = gr.Markdown(visible=False)
        photo_gallery = gr.Gallery(label="날짜별 정면·근접 사진", columns=3, visible=False)
        causes_card = gr.HTML()
        product_history_card = gr.HTML()

    with gr.Column(visible=False, elem_classes=["page-content"]) as cosmetics_page:
        gr.HTML('<h1 class="page-heading">내 화장대</h1>')
        cosmetics_card = gr.HTML(empty_card("리포트를 생성하면 7일 기록에 나온 제품이 표시돼요."))
        cosmetics_ingredients = gr.HTML()

    with gr.Row(elem_id="bottom-navigation"):
        nav_buttons = [
            gr.Button(label, elem_classes=["nav-button", "active"] if index == 0 else ["nav-button"])
            for index, label in enumerate(("⌂ 홈", "▤ 리포트", "▥ 7일 기록", "◇ 내 화장대"))
        ]

    navigation_outputs = [home_page, report_page, history_page, cosmetics_page, *nav_buttons]
    scroll_top = "() => { window.scrollTo(0, 0); }"
    for target, button in zip(PAGES, nav_buttons):
        button.click(fn=lambda page=target: show_page(page), outputs=navigation_outputs, api_visibility="private").then(fn=None, js=scroll_top)

    # 반환 순서는 위에서 선언한 디자인 카드와 일치해야 합니다.
    report_button.click(
        fn=create_report,
        inputs=[scenario_input, csv_input, image_input, location_input],
        outputs=[
            *navigation_outputs, home_weather, home_week, report_status, skin_card, pattern_card,
            routine_card, report_ingredients, report_output, history_week, chart_output, causes_card,
            product_history_card, photos_note, photo_gallery, cosmetics_card, cosmetics_ingredients,
        ],
        api_visibility="private",
    ).then(fn=None, js=scroll_top)


if __name__ == "__main__":
    # 오늘 얼굴 사진은 로컬 앱에서 처리합니다.
    demo.launch(css=CSS, theme=THEME, server_name="127.0.0.1", share=False)
