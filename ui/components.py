import math
import base64
from pathlib import Path
from datetime import datetime
from html import escape

# ========================================
# 공통 SVG 아이콘
# ========================================
# ========================================
# 로고 이미지 로드
# ========================================
def load_logo_base64():

    logo_path = (
        Path(__file__).resolve().parent
        / "assets"
        / "olive_you_logo.png"
    )

    if not logo_path.exists():
        return ""

    with open(logo_path, "rb") as file:
        encoded = base64.b64encode(file.read()).decode("utf-8")

    return encoded

def icon(name, size=22):

    icons = {
        "sun": """
            <circle cx="12" cy="12" r="4"/>
            <path d="M12 2v2M12 20v2M2 12h2M20 12h2
                     M5 5l2 2M17 17l2 2M5 19l2-2M17 7l2-2"/>
        """,
        "moon": """
            <path d="M20 15A9 9 0 0 1 9 4
                     A9 9 0 1 0 20 15z"/>
        """,
        "drop": """
            <path d="M12 3C9 8 5 12 5 16
                     a7 7 0 0 0 14 0c0-4-4-8-7-13z"/>
        """,
        "temperature": """
            <path d="M9 14V5a3 3 0 0 1 6 0v9
                     a5 5 0 1 1-6 0z"/>
            <path d="M12 8v9"/>
        """,
        "wind": """
            <path d="M3 8h14a3 3 0 1 0-3-3
                     M3 12h18
                     M3 16h12a3 3 0 1 1-3 3"/>
        """,
        "camera": """
            <rect x="3" y="6" width="18" height="15" rx="3"/>
            <path d="M8 6l2-3h4l2 3"/>
            <circle cx="12" cy="13" r="4"/>
        """,
        "leaf": """
            <path d="M20 4C7 3 3 9 5 16
                     c7 5 15-1 15-12zM4 21L16 9"/>
        """,
        "check": """
            <path d="M5 12l4 4L19 6"/>
        """,
        "alert": """
            <path d="M12 3L2 21h20L12 3z"/>
            <path d="M12 9v5M12 17v1"/>
        """
    }

    return f"""
    <svg width="{size}" height="{size}"
         viewBox="0 0 24 24"
         fill="none"
         stroke="currentColor"
         stroke-width="1.7"
         stroke-linecap="round"
         stroke-linejoin="round">

        {icons.get(name, "")}

    </svg>
    """


# ========================================
# 1. 상단 헤더
# ========================================
def render_header(preview=True):

    logo_base64 = load_logo_base64()

    # 로고 파일이 있으면 이미지 표시
    if logo_base64:
        logo_html = f"""
        <img
            src="data:image/png;base64,{logo_base64}"
            alt="olive you logo"
            class="brand-logo-image"
        >
        """
    else:
        # 로고 파일이 없을 때 대비용
        logo_html = """
        <div class="brand-logo-text">olive you.</div>
        """

    preview_badge = '<div class="preview-label">PREVIEW</div>' if preview else ""
    return f"""
    <header class="app-header">

        <div class="brand-area">
            {logo_html}
        </div>

        {preview_badge}

    </header>
    """


# ========================================
# 2. 홈 화면 인사말
# ========================================
def render_greeting():

    now = datetime.now()

    weekdays = [
        "월요일", "화요일", "수요일",
        "목요일", "금요일", "토요일", "일요일"
    ]

    today = (
        f"{now.month}월 {now.day}일 "
        f"{weekdays[now.weekday()]}"
    )

    # 시간대별 인사말 설정
    if 5 <= now.hour < 12:
        greeting = "좋은 아침이에요!"

    elif 12 <= now.hour < 18:
        greeting = "좋은 오후예요!"

    else:
        greeting = "오늘도 수고했어요!"

    return f"""
    <div class="greeting">

        <div class="small-date">
            {today}
        </div>

        <h1>
            {greeting}<br>

            오늘의 <span class="greeting-highlight">피부 리포트</span>를<br>

            받아볼까요?
        </h1>

        <p>
            피부와 일상을 연결하는 나만의 뷰티 케어
        </p>

    </div>
    """


# ========================================
# 3. 오늘의 피부 환경
# ========================================
def render_weather(weather, source_label="날씨 목업 데이터"):

    temperature = weather["temperature"]
    humidity = weather["humidity"]
    uv = weather["uv_index"]
    pm10 = weather["pm10"]

    # 기존 날씨 판단 기준을 활용하여
    # 피부 관리 방향으로 변환
    items = [
        (
            "drop",
            "습도",
            f"{humidity}%",
            "보습 강화" if humidity < 35 else "기본 보습",
            humidity < 35
        ),
        (
            "sun",
            "자외선",
            str(uv),
            "차단 강화" if uv >= 6 else "자외선 관리",
            uv >= 6
        ),
        (
            "temperature",
            "기온",
            f"{temperature}°C",
            "피부 보호" if temperature < 5 else "기본 관리",
            temperature < 5
        ),
        (
            "wind",
            "미세먼지",
            str(pm10),
            "세안 관리" if pm10 >= 81 else "기본 세안",
            pm10 >= 81
        )
    ]

    cards = ""

    for symbol, label, value, care, warning in items:

        color = "warning" if warning else ""

        cards += f"""
        <div class="skin-env-item">

            <div class="skin-env-icon">
                {icon(symbol)}
            </div>

            <div class="skin-env-label">
                {label} {value}
            </div>

            <div class="skin-env-care {color}">
                {care}
            </div>

        </div>
        """

    # 오늘의 환경 기반 관리 키워드
    care_keywords = []

    if humidity < 35:
        care_keywords.append("보습")

    if uv >= 6:
        care_keywords.append("자외선 차단")

    if temperature < 5:
        care_keywords.append("피부 보호")

    if pm10 >= 81:
        care_keywords.append("세안 관리")

    if care_keywords:
        today_focus = " · ".join(care_keywords)

    else:
        today_focus = "기본 보습 · 피부 보호"

    return f"""
    <section class="olive-card skin-environment">

        <div class="card-heading">

            <h2>오늘의 피부 환경</h2>

            <span>
                {escape(str(weather["location"]))}
            </span>

        </div>

        <div class="environment-focus">

            <div class="eyebrow">
                TODAY'S SKIN CARE
            </div>

            <strong>{today_focus}</strong>

            <p>
                오늘의 환경에 맞춰 피부를 관리해 보세요.
            </p>

        </div>

        <div class="skin-env-grid">
            {cards}
        </div>

        <p class="muted">
            미세먼지 단위: ㎍/㎥ · {escape(source_label)}
        </p>

    </section>
    """


# ========================================
# 4. 최근 7일 기록
# ========================================
def render_week(pattern, dates=None):

    # 디자인용 예시 날짜
    is_example = dates is None
    if is_example:
        dates = [
            "2026-11-20", "2026-11-21", "2026-11-22", "2026-11-23",
            "2026-11-24", "2026-11-25", "2026-11-26",
        ]

    weekdays = ["월화수목금토일"[datetime.fromisoformat(date).weekday()] for date in dates]

    bad_days = pattern.get("bad_days", [])

    cells = ""

    for date, weekday in zip(dates, weekdays):

        is_bad = date in bad_days

        color = "bad" if is_bad else "good"

        cells += f"""
        <div class="week-day">

            <span>{weekday}</span>

            <div class="day-circle {color}">
                {date[-2:]}
            </div>

        </div>
        """

    return f"""
    <section class="olive-card">

        <div class="card-heading">

            <h2>최근 7일 피부 기록</h2>

            <span>{len(dates)}/7 · {"예시 기록" if is_example else "CSV 기록"}</span>

        </div>

        <div class="week-grid">
            {cells}
        </div>

        <div class="legend">

            <span>
                <i class="legend-dot mint"></i>
                일반 기록
            </span>

            <span>
                <i class="legend-dot coral"></i>
                악화 날짜
            </span>

        </div>

    </section>
    """


# ========================================
# 5. 피부 분석 레이더 차트
# ========================================
def render_radar(skin):

    labels = [
        "붉은기",
        "유분",
        "피부결",
        "모공",
        "잡티",
        "수분",
        "색소"
    ]

    keys = [
        "redness",
        "oiliness",
        "texture",
        "pores",
        "blemishes",
        "hydration",
        "pigment"
    ]

    scores = [
        max(0, min(1, float(skin["scores"].get(key, 0))))
        for key in keys
    ]

    cx = 160
    cy = 160
    radius = 100
    count = len(labels)

    # 각 지표의 좌표 계산
    def point(index, scale):

        angle = 2 * math.pi * index / count

        x = cx + radius * scale * math.sin(angle)
        y = cy - radius * scale * math.cos(angle)

        return x, y

    # 다각형 배경 격자 생성
    grid = ""

    for scale in [0.25, 0.5, 0.75, 1]:

        points = " ".join(
            f"{point(i, scale)[0]},{point(i, scale)[1]}"
            for i in range(count)
        )

        grid += f"""
        <polygon points="{points}"
                 fill="none"
                 stroke="#D5E8E3"
                 stroke-width="1.2"/>
        """

    # 그래프 축 및 지표 이름
    axes = ""
    names = ""

    for i, label in enumerate(labels):

        x, y = point(i, 1)
        lx, ly = point(i, 1.30)

        axes += f"""
        <line x1="{cx}" y1="{cy}"
              x2="{x}" y2="{y}"
              stroke="#D5E8E3"/>
        """

        names += f"""
        <text x="{lx}" y="{ly}"
              font-size="12"
              text-anchor="middle"
              dominant-baseline="middle"
              fill="#111111">

            {label}

        </text>
        """

    # 피부 점수에 따른 다각형 생성
    data_points = " ".join(
        f"{point(i, score)[0]},{point(i, score)[1]}"
        for i, score in enumerate(scores)
    )

    # 각 점수 위치에 원형 마커 생성
    dots = ""

    for i, score in enumerate(scores):

        x, y = point(i, score)

        dots += f"""
        <circle cx="{x}" cy="{y}" r="4"
                fill="#267F75">

            <title>{labels[i]}: {score:.0%}</title>

        </circle>
        """

    return f"""
    <div class="radar-chart">

        <svg viewBox="0 0 320 320"
             role="img"
             aria-label="7가지 피부 지표 레이더 차트">

            {grid}
            {axes}

            <polygon points="{data_points}"
                     fill="#99ECE4"
                     fill-opacity="0.6"
                     stroke="#267F75"
                     stroke-width="2.5"
                     stroke-linejoin="round"/>

            {dots}
            {names}

        </svg>

        <p class="muted center">
            7가지 이미지 기반 피부 지표
        </p>

    </div>
    """


# ========================================
# 6. 피부 분석 결과
# ========================================
def render_skin(skin):

    labels = {
        "redness": "붉은기",
        "oiliness": "유분",
        "texture": "피부결",
        "pores": "모공",
        "blemishes": "잡티",
        "hydration": "수분 지표",
        "pigment": "색소"
    }

    rows = ""

    for key, label in labels.items():

        score = float(skin["scores"].get(key, 0))

        # 0~1 사이 점수를 백분율로 변환
        percent = max(0, min(100, score * 100))

        # 기존 피부 특징 판단 기준 유지
        if key == "hydration":
            warning = score <= 0.4

        else:
            warning = score >= 0.6

        color = "warning" if warning else ""

        rows += f"""
        <div class="score-row">

            <span>{label}</span>

            <div class="score-track">

                <div class="score-fill {color}"
                     style="width:{percent}%">

                </div>

            </div>

            <strong>{percent:.0f}%</strong>

        </div>
        """

    # 피부 특징 태그
    tags = "".join(
        f'<span class="tag caution">{escape(str(s))}</span>'
        for s in skin.get("symptoms", [])
    )

    if not tags:

        tags = """
        <span class="tag">
            특이 특징 없음
        </span>
        """

    return f"""
    <section class="olive-card">

        <div class="card-heading">

            <h2>오늘의 피부 상태</h2>

            <span>7개 지표</span>

        </div>

        {render_radar(skin)}

        <div class="score-list">
            {rows}
        </div>

        <div class="skin-summary">

            <strong>오늘의 피부 특징</strong>

            <div class="tags">
                {tags}
            </div>

        </div>

        <p class="muted">
            이미지 기반 추정 지표이며 의학적 진단이
            아닙니다. 백분율은 분석 점수를 환산한
            값으로 실제 피부 수분 함량이나 질환 발생
            확률을 의미하지 않습니다.
        </p>

    </section>
    """


# ========================================
# 7. 개인 패턴 분석
# ========================================
def render_pattern(pattern):

    labels = {
        "low_humidity": "건조한 환경",
        "high_uv": "높은 자외선",
        "high_pm": "미세먼지",
        "cold": "낮은 기온"
    }

    conditions = [
        labels.get(value, value)
        for value in pattern.get("sensitive_weather", [])
    ]

    title = (
        ", ".join(conditions) + "에 민감한 경향"
        if conditions
        else "나의 피부 패턴"
    )

    evidence = "".join(
        f"<p>{escape(str(item))}</p>"
        for item in pattern.get("evidence", [])
    )

    if not evidence:

        evidence = """
        <p>확인된 개인 패턴이 없습니다.</p>
        """

    return f"""
    <section class="insight-card">

        <div class="eyebrow">
            MY SKIN INSIGHT
        </div>

        <h2>{escape(title)}</h2>

        {evidence}

        <div class="muted">
            개인 기록 기반 연관성 분석
        </div>

    </section>
    """


# ========================================
# 8. 상세 맞춤 루틴
# ========================================
def render_routine(routine):

    times = [
        (
            "morning", "MORNING",
            "아침", "외출 전", "sun"
        ),
        (
            "daytime", "DAYTIME",
            "낮", "외출 중", "drop"
        ),
        (
            "evening", "NIGHT",
            "저녁", "취침 전", "moon"
        )
    ]

    timeline = ""

    # 실제 routine dict의 내용을 출력
    for key, english, title, time, symbol in times:

        steps = ""

        for i, step in enumerate(
            routine.get(key, []), start=1
        ):

            steps += f"""
            <div class="routine-step">

                <span class="step-number">{i}</span>

                <span>{escape(str(step))}</span>

            </div>
            """

        timeline += f"""
        <div class="timeline-item">

            <div class="timeline-icon">
                {icon(symbol, 22)}
            </div>

            <div class="timeline-content">

                <div class="routine-time">
                    {english}
                </div>

                <div class="routine-heading">

                    <h3>{title} 루틴</h3>

                    <span>{time}</span>

                </div>

                {steps}

            </div>

        </div>
        """

    # 집중 관리 항목
    flag_names = {
        "mist": "보습 미스트",
        "reapply_sunscreen": "자외선 차단 강화",
        "double_cleansing": "클렌징 관리"
    }

    flags = routine.get("flags", {})

    focus = [
        label
        for key, label in flag_names.items()
        if flags.get(key)
    ]

    focus_tags = "".join(
        f'<span class="focus-tag">{label}</span>'
        for label in focus
    )

    if not focus_tags:

        focus_tags = """
        <span class="focus-tag">
            기본 피부 관리
        </span>
        """

    # 추천 근거 출력
    reasons = "".join(
        f'<li>{escape(str(reason))}</li>'
        for reason in routine.get("reasons", [])
    )

    return f"""
    <section class="olive-card">

        <div class="card-heading">

            <h2>오늘 하루 루틴</h2>

            <span>DAILY CARE</span>

        </div>

        <div class="routine-focus">

            <strong>오늘의 집중 관리</strong>

            <div class="tags">
                {focus_tags}
            </div>

        </div>

        <div class="timeline">
            {timeline}
        </div>

        <details class="reason-details">

            <summary>이렇게 추천한 이유</summary>

            <ul>{reasons}</ul>

        </details>

        <p class="muted">
            프로젝트용 추천입니다. 실제 제품 사용과
            피부 자극 여부에 따라 관리 방법을 조절하세요.
        </p>

    </section>
    """


# ========================================
# 9. 추천 및 주의 성분
# ========================================
def render_ingredients():

    # 디자인 미리보기용 성분 데이터
    ingredients = [
        (
            "세라마이드",
            "Ceramide",
            "피부 장벽 보호 및 보습 관리",
            "장벽 관리"
        ),
        (
            "판테놀",
            "Panthenol",
            "피부 진정 및 수분 유지",
            "진정"
        ),
        (
            "히알루론산",
            "Hyaluronic Acid",
            "수분 유지 및 보습 관리",
            "수분"
        )
    ]

    cards = ""

    for name, english, desc, tag in ingredients:

        cards += f"""
        <div class="ingredient-item">

            <div class="ingredient-icon">
                {icon("leaf")}
            </div>

            <div class="ingredient-info">

                <strong>{name}</strong>

                <span class="muted">{english}</span>

                <p>{desc}</p>

            </div>

            <span class="tag">{tag}</span>

        </div>
        """

    return f"""
    <section class="olive-card">

        <div class="card-heading">

            <h2>나에게 맞는 성분</h2>

            <span>추천 예시</span>

        </div>

        {cards}

        <details class="reason-details">

            <summary>성분 추천 근거 및 출처</summary>

            <p class="muted">
                실제 RAG 추천 결과와 출처 연결 예정
            </p>

        </details>

    </section>

    <section class="caution-card">

        <div class="caution-heading">

            {icon("alert")}

            <h2>주의 성분</h2>

        </div>

        <div class="caution-content">

            <strong>개인별 주의 성분 확인</strong>

            <p>
                실제 성분 추천 결과를 연결하면
                개인 피부 패턴에 따른 주의 성분과
                판단 근거가 표시됩니다.
            </p>

        </div>

        <p class="muted">
            현재는 디자인 예시이며 개인 분석 결과가 아닙니다.
        </p>

    </section>
    """


# ========================================
# 10. 7일간 피부 변화 그래프
# ========================================
def render_history_chart(pattern):

    # 실제 CSV 연결 전까지 사용하는 가상 예시
    redness = [
        0.62, 0.36, 0.42, 0.75,
        0.40, 0.36, 0.38
    ]

    hydration = [
        0.35, 0.62, 0.58, 0.31,
        0.60, 0.65, 0.63
    ]

    dates = [
        "20", "21", "22", "23",
        "24", "25", "26"
    ]

    # 그래프 좌표 계산
    def point(i, score):

        x = 34 + i * 44
        y = 160 - score * 135

        return x, y

    grid = ""

    # 백분율 기준 Y축 표시
    for value in [0, 0.25, 0.5, 0.75, 1]:

        y = 160 - value * 135

        grid += f"""
        <line x1="34" y1="{y}"
              x2="298" y2="{y}"
              stroke="#DDE9E5"
              stroke-dasharray="3 4"/>

        <text x="28" y="{y + 4}"
              text-anchor="end"
              font-size="9"
              fill="#647873">

            {value:.0%}

        </text>
        """

    # 피부 변화 선 그래프 생성
    def draw_line(values, color):

        points = " ".join(
            f"{point(i, v)[0]},{point(i, v)[1]}"
            for i, v in enumerate(values)
        )

        dots = ""

        for i, value in enumerate(values):

            x, y = point(i, value)

            dots += f"""
            <circle cx="{x}" cy="{y}" r="3.5"
                    fill="{color}">

                <title>{value:.0%}</title>

            </circle>
            """

        return f"""
        <polyline points="{points}"
                  fill="none"
                  stroke="{color}"
                  stroke-width="2.5"
                  stroke-linejoin="round"/>

        {dots}
        """

    # 날짜 표시
    labels = ""

    for i, date in enumerate(dates):

        labels += f"""
        <text x="{34 + i * 44}" y="182"
              text-anchor="middle"
              font-size="10"
              fill="#647873">

            {date}

        </text>
        """

    return f"""
    <section class="olive-card">

        <div class="card-heading">

            <h2>피부 변화 추이</h2>

            <span>11.20 – 11.26</span>

        </div>

        <div class="legend">

            <span>

                <i class="legend-dot teal"></i>

                수분 지표

            </span>

            <span>

                <i class="legend-dot coral"></i>

                붉은기

            </span>

        </div>

        <div class="history-chart">

            <svg viewBox="0 0 320 195"
                 role="img"
                 aria-label="7일 피부 변화 예시 그래프">

                {grid}

                {draw_line(hydration, "#267F75")}
                {draw_line(redness, "#D18B79")}

                {labels}

            </svg>

        </div>

        <p class="muted">
            가상 예시 그래프 · 실제 CSV 연결 예정
        </p>

    </section>
    """


# ========================================
# 11. 피부 악화 원인 후보
# ========================================
def render_causes(pattern):

    products = pattern.get("suspect_products", [])

    product_text = (
        ", ".join(str(p) for p in products)
        if products
        else "확인된 의심 제품 없음"
    )

    evidence = "".join(
        f"""
        <div class="cause-item">

            <span class="cause-number">{i}</span>

            <p>{escape(str(item))}</p>

        </div>
        """
        for i, item in enumerate(
            pattern.get("evidence", []), start=1
        )
    )

    if not evidence:

        evidence = """
        <p>확인된 원인 후보 없음</p>
        """

    return f"""
    <section class="olive-card">

        <div class="card-heading">

            <h2>피부 악화 원인 후보</h2>

        </div>

        {evidence}

        <div class="skin-summary">

            <strong>의심 제품</strong>

            <p>{escape(product_text)}</p>

        </div>

        <p class="muted">
            연관성 분석 결과이며 인과관계가
            확인된 것은 아닙니다.
        </p>

    </section>
    """


# ========================================
# 12. 제품 사용 기록
# ========================================
def render_product_history():

    # 실제 CSV 연결 전까지 목업 데이터 사용
    products = [
        ("수분 토너", [1, 1, 1, 1, 1, 1, 1]),
        ("보습 크림", [1, 1, 1, 1, 1, 1, 1]),
        ("선크림", [1, 0, 1, 1, 1, 0, 1]),
        ("클렌징 제품", [0, 1, 0, 1, 0, 1, 0])
    ]

    rows = ""

    for name, records in products:

        dots = "".join(
            f'<span class="product-dot {"used" if v else ""}"></span>'
            for v in records
        )

        rows += f"""
        <div class="product-row">

            <span>{name}</span>

            {dots}

        </div>
        """

    return f"""
    <section class="olive-card">

        <div class="card-heading">

            <h2>제품 사용 기록</h2>

            <span>예시</span>

        </div>

        <div class="product-row product-days">

            <span></span>

            <span>금</span>
            <span>토</span>
            <span>일</span>
            <span>월</span>
            <span>화</span>
            <span>수</span>
            <span>목</span>

        </div>

        {rows}

        <div class="legend">

            <span>
                <i class="legend-dot teal"></i> 사용
            </span>

            <span>
                <i class="legend-dot gray"></i> 미사용
            </span>

        </div>

    </section>
    """


# ========================================
# 13. 내 화장대 화면
# ========================================
def render_cosmetics():

    products = [
        ("01", "수분 토너", "스킨케어"),
        ("02", "보습 크림", "스킨케어"),
        ("03", "선크림", "자외선 차단"),
        ("04", "클렌징 제품", "클렌징")
    ]

    cards = ""

    for number, name, category in products:

        cards += f"""
        <div class="cosmetic-item">

            <div class="cosmetic-number">
                {number}
            </div>

            <div class="ingredient-info">

                <strong>{name}</strong>

                <span class="muted">{category}</span>

            </div>

            <span class="tag">
                예시 제품
            </span>

        </div>
        """

    return f"""
    <section class="olive-card">

        <div class="card-heading">

            <h2>나의 사용 제품</h2>

            <span>{len(products)}개</span>

        </div>

        {cards}

        <p class="muted">
            실제 제품 목록 및 성분 정보 연결 예정
        </p>

    </section>
    """


# ========================================
# 14. AI 종합 리포트
# ========================================
def render_report():

    return """
    <section class="report-card">

        <div class="eyebrow">
            YOUR BEAUTY REPORT
        </div>

        <h2>오늘의 피부 관리 제안</h2>

        <p>
            오늘의 피부 환경과 개인 기록을 고려하여
            보습, 진정, 자외선 차단을 중심으로
            관리하는 예시 루틴입니다.
        </p>

        <small>종합 리포트 디자인 예시</small>

    </section>
    """
