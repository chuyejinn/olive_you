import gradio as gr
import json

from pathlib import Path
from html import escape

from ui.components import (
    render_header,
    render_greeting,
    render_weather,
    render_week,
    render_skin,
    render_pattern,
    render_routine,
    render_ingredients,
    render_history_chart,
    render_causes,
    render_product_history,
    render_cosmetics,
    render_report
)


# ========================================
# 1. 파일 경로 및 CSS 설정
# ========================================

BASE_DIR = Path(__file__).resolve().parent

css = (BASE_DIR / "ui" / "style.css").read_text(
    encoding="utf-8"
)


# ========================================
# 2. 목업 데이터 불러오기
# ========================================

def load_json(filename):

    path = BASE_DIR / "data" / filename

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


skin = load_json("mock_skin.json")
weather = load_json("mock_weather.json")
pattern = load_json("mock_pattern.json")
routine = load_json("mock_routine.json")


# ========================================
# 3. 화면 전환 함수
# ========================================

def show_page(target):

    pages = [
        "home",
        "report",
        "history",
        "cosmetics"
    ]

    # 선택된 화면만 보이도록 설정
    page_updates = [
        gr.update(visible=(page == target))
        for page in pages
    ]

    # 현재 선택된 메뉴에 라임색 적용
    button_updates = [
        gr.update(
            elem_classes=[
                "nav-button",
                "active"
            ] if page == target else [
                "nav-button"
            ]
        )
        for page in pages
    ]

    return tuple(
        page_updates + button_updates
    )


# ========================================
# 4. 디자인용 리포트 생성 이벤트
# ========================================

def preview_report(image, location, csv_file):

    # 디자인 확인용으로 API는 호출하지 않음
    if not location or not location.strip():

        return (
            *show_page("home"),
            "현재 지역을 입력해 주세요."
        )

    # 실제 얼굴 사진 및 CSV 분석은 연결 예정
    return (
        *show_page("report"),
        "목업 리포트를 표시합니다."
    )


# ========================================
# 5. 전체 앱 화면
# ========================================

with gr.Blocks(
    title="OLIVE YOU",
    fill_width=True
) as demo:

    # 모든 화면에 공통으로 표시되는 헤더
    gr.HTML(render_header())


    # ====================================
    # PAGE 1. 홈
    # ====================================

    with gr.Column(
        visible=True,
        elem_classes=["page-content"]
    ) as home_page:

        gr.HTML(render_greeting())

        # 오늘의 날씨
        gr.HTML(render_weather(weather))

        # 얼굴 사진 및 지역 입력
        with gr.Column(
            elem_classes=["input-card"]
        ):

            gr.HTML("""
                <div class="card-heading">
                    <h2>오늘 얼굴 사진</h2>
                </div>
                <p class="muted">
                    밝은 곳에서 정면으로 촬영해 주세요.
                </p>
            """)

            image_input = gr.Image(
                label="사진 찍기 또는 업로드",
                sources=["upload", "webcam"],
                type="filepath",
                height=220
            )

            location_input = gr.Textbox(
                label="현재 지역",
                value="서울 강남",
                placeholder="지역을 입력해 주세요"
            )

            csv_input = gr.File(
                label="7일간의 피부 기록",
                file_types=[".csv"],
                type="filepath"
            )

        # 최근 7일 기록
        gr.HTML(render_week(pattern))

        # 리포트 받기 버튼
        report_button = gr.Button(
            "오늘 리포트 받기 →",
            elem_classes=["primary-button"]
        )

        status = gr.Markdown(
            "디자인 미리보기 · 사진 없이도 확인 가능",
            elem_classes=["status-text"]
        )


    # ====================================
    # PAGE 2. 오늘의 리포트
    # ====================================

    with gr.Column(
        visible=False,
        elem_classes=["page-content"]
    ) as report_page:

        location = escape(
            str(weather.get("location", ""))
        )

        gr.HTML(f"""
            <h1 class="page-heading">
                오늘의 뷰티 리포트
            </h1>

            <p class="page-subtitle">
                {location}
                · 습도 {weather["humidity"]}%
                · 목업 분석
            </p>
        """)

        # 레이더 차트 + 피부 세부 지표
        gr.HTML(render_skin(skin))

        # 7일 개인 패턴
        gr.HTML(render_pattern(pattern))

        # 아침 · 낮 · 저녁 상세 루틴
        gr.HTML(render_routine(routine))

        # 추천 및 주의 성분
        gr.HTML(render_ingredients())

        # AI 종합 리포트
        gr.HTML(render_report())


    # ====================================
    # PAGE 3. 7일 기록
    # ====================================

    with gr.Column(
        visible=False,
        elem_classes=["page-content"]
    ) as history_page:

        gr.HTML("""
            <h1 class="page-heading">
                7일 기록
            </h1>

            <p class="page-subtitle">
                11.20 – 11.26 · 나의 피부 변화
            </p>
        """)

        # 최근 7일 캘린더
        gr.HTML(render_week(pattern))

        # 피부 변화 그래프
        gr.HTML(render_history_chart(pattern))

        # 악화 원인 후보
        gr.HTML(render_causes(pattern))

        # 제품 사용 기록
        gr.HTML(render_product_history())


    # ====================================
    # PAGE 4. 내 화장대
    # ====================================

    with gr.Column(
        visible=False,
        elem_classes=["page-content"]
    ) as cosmetics_page:

        gr.HTML("""
            <h1 class="page-heading">
                내 화장대
            </h1>

            <p class="page-subtitle">
                내가 사용하는 화장품과 성분
            </p>
        """)

        # 사용 제품 목록
        gr.HTML(render_cosmetics())

        # 추천 및 주의 성분
        gr.HTML(render_ingredients())


    # ====================================
    # 6. 하단 고정 네비게이션
    # ====================================

    with gr.Row(
        elem_id="bottom-navigation"
    ):

        nav_home = gr.Button(
            "⌂ 홈",
            elem_classes=[
                "nav-button",
                "active"
            ]
        )

        nav_report = gr.Button(
            "▤ 리포트",
            elem_classes=["nav-button"]
        )

        nav_history = gr.Button(
            "▥ 7일 기록",
            elem_classes=["nav-button"]
        )

        nav_cosmetics = gr.Button(
            "◇ 내 화장대",
            elem_classes=["nav-button"]
        )


    # ====================================
    # 7. 화면 전환 이벤트 연결
    # ====================================

    navigation_outputs = [
        home_page,
        report_page,
        history_page,
        cosmetics_page,
        nav_home,
        nav_report,
        nav_history,
        nav_cosmetics
    ]

    # 메뉴 전환 후 화면 맨 위로 이동
    scroll_top = """
    () => {
        window.scrollTo(0, 0);
    }
    """

    nav_home.click(
        fn=lambda: show_page("home"),
        inputs=None,
        outputs=navigation_outputs
    ).then(
        fn=None,
        js=scroll_top
    )

    nav_report.click(
        fn=lambda: show_page("report"),
        inputs=None,
        outputs=navigation_outputs
    ).then(
        fn=None,
        js=scroll_top
    )

    nav_history.click(
        fn=lambda: show_page("history"),
        inputs=None,
        outputs=navigation_outputs
    ).then(
        fn=None,
        js=scroll_top
    )

    nav_cosmetics.click(
        fn=lambda: show_page("cosmetics"),
        inputs=None,
        outputs=navigation_outputs
    ).then(
        fn=None,
        js=scroll_top
    )

    # 홈에서 리포트 받기 버튼 클릭
    report_button.click(
        fn=preview_report,
        inputs=[
            image_input,
            location_input,
            csv_input
        ],
        outputs=[
            *navigation_outputs,
            status
        ]
    ).then(
        fn=None,
        js=scroll_top
    )


# ========================================
# 8. Gradio 테마 설정
# ========================================

theme = gr.themes.Soft(
    primary_hue="teal",
    neutral_hue="gray"
).set(
    body_background_fill="#E9F1EF",
    body_background_fill_dark="#E9F1EF",

    body_text_color="#111111",
    body_text_color_dark="#111111",

    block_background_fill="#FFFFFF",
    block_background_fill_dark="#FFFFFF",

    block_border_color="#DDE9E5",
    block_border_color_dark="#DDE9E5",

    input_background_fill="#F8FCFB",
    input_background_fill_dark="#F8FCFB",

    button_primary_background_fill="#C8FF3D",
    button_primary_background_fill_dark="#C8FF3D",

    button_primary_text_color="#111111",
    button_primary_text_color_dark="#111111"
)


# ========================================
# 9. 서버 실행
# ========================================

if __name__ == "__main__":

    demo.launch(
        css=css,
        theme=theme,
        server_name="0.0.0.0",
        server_port=7861,
        inbrowser=True,
        share=True
    )
