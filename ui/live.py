import re
from html import escape
from urllib.parse import urlsplit

import pandas as pd
from matplotlib.figure import Figure

from ui.components import icon


SKIN_LABELS = {
    "redness": "Redness", "oiliness": "Oiliness", "texture": "Texture",
    "pores": "Pores", "blemishes": "Blemishes", "hydration": "Hydration", "pigment": "Pigment",
}


def read_records(csv_path):
    # CSV에서 날짜와 7개 점수를 검증하고 날짜 순서대로 정리합니다.
    records = pd.read_csv(csv_path, encoding="utf-8-sig")
    required = {"scenario_id", "date", "products", "temperature", "humidity", "uv_index", "pm10", *SKIN_LABELS}
    missing = required - set(records.columns)
    if missing:
        raise ValueError(f"누락된 CSV 컬럼 · {', '.join(sorted(missing))}")

    records["date"] = pd.to_datetime(records["date"], errors="coerce").dt.normalize()
    if len(records) != 7 or records["date"].isna().any() or records["date"].duplicated().any():
        raise ValueError("유효한 날짜가 서로 다른 7일치 기록을 넣어 주세요.")

    columns = list(SKIN_LABELS)
    scores = records[columns].apply(pd.to_numeric, errors="coerce")
    if not (scores.ge(0) & scores.le(1)).all().all():
        raise ValueError("피부 지표 7개는 모두 0~1 사이 숫자여야 해요.")
    records[columns] = scores
    return records.sort_values("date")


def make_skin_chart(records):
    # 기존의 7일치 그래프를 같은 CSV 값으로 팀 UI에 표시합니다.
    figure = Figure(figsize=(8, 4), layout="constrained")
    axes = figure.subplots()
    dates = records["date"].dt.strftime("%m-%d")
    colors = ("#af4560", "#a46b23", "#42866d", "#426c88", "#7055a0", "#107477", "#454853")
    for (key, label), color in zip(SKIN_LABELS.items(), colors):
        axes.plot(dates, records[key], color=color, marker="o", linewidth=1.8, label=label)
    axes.set(ylabel="Skin score", ylim=(0, 1))
    axes.grid(axis="y", alpha=0.23)
    axes.legend(ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.15))
    return figure


def render_live_chart(records, pattern):
    # 미리보기 디자인의 '피부 변화 추이'와 같은 모양으로 실제 7일 CSV 값을 그립니다.
    labels = records["date"].dt.day.astype(str).tolist()
    days = records["date"].dt.strftime("%Y-%m-%d").tolist()

    def point(i, value):
        return 34 + i * 44, round(160 - float(value) * 135, 1)

    parts = []
    for value in (0, 0.25, 0.5, 0.75, 1):
        y = round(160 - value * 135, 1)
        parts.append(
            f'<line x1="34" y1="{y}" x2="298" y2="{y}" stroke="#DDE9E5" stroke-dasharray="3 4"/>'
            f'<text x="28" y="{y + 4}" text-anchor="end" font-size="9" fill="#647873">{value:.2f}</text>'
        )
    for key, label, color in (("hydration", "수분 지표", "#267F75"), ("redness", "붉은기", "#D18B79")):
        values = records[key].tolist()
        points = " ".join("%s,%s" % point(i, v) for i, v in enumerate(values))
        parts.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linejoin="round"/>')
        for i, value in enumerate(values):
            x, y = point(i, value)
            parts.append(f'<circle cx="{x}" cy="{y}" r="3.5" fill="{color}"><title>{days[i]} · {label} {value:.2f}</title></circle>')
    for i, label in enumerate(labels):
        parts.append(f'<text x="{34 + i * 44}" y="182" text-anchor="middle" font-size="10" fill="#647873">{escape(label)}</text>')

    period = f"{records['date'].iloc[0]:%m.%d} – {records['date'].iloc[-1]:%m.%d}"
    return f"""
    <section class="olive-card">
        <div class="card-heading"><h2>피부 변화 추이</h2><span>{period}</span></div>
        <div class="legend">
            <span><i class="legend-dot teal"></i>수분 지표</span>
            <span><i class="legend-dot coral"></i>붉은기</span>
        </div>
        <div class="history-chart">
            <svg viewBox="0 0 320 195" role="img" aria-label="7일간 수분 지표와 붉은기 변화 그래프">
                {"".join(parts)}
            </svg>
        </div>
        <p class="muted">7일 기록 CSV의 실제 값 · 수분은 높을수록, 붉은기는 낮을수록 좋아요</p>
    </section>"""


def render_report_card(markdown, skin, pattern):
    # AI 리포트의 '오늘 피부 상태 요약'을 디자인의 다크 리포트 카드로 보여줍니다.
    body = markdown.split("## 추천·주의 성분")[0].split("## 아침 루틴")[0]
    lines = []
    for raw in body.splitlines():
        text = raw.strip().lstrip("#>-*").strip().replace("**", "")
        if not text or text in ("오늘 하루 뷰티 리포트", "오늘 피부 상태 요약") or text.startswith("자동 작성"):
            continue
        lines.append(f"<p>{escape(text)}</p>")
    summary = "".join(lines) or "<p>오늘의 분석 결과를 바탕으로 루틴을 준비했어요.</p>"

    tags = [*skin.get("symptoms", []), *(f"원인 후보 · {name}" for name in pattern.get("suspect_products", []))]
    tag_html = "".join(f"<span>{escape(tag)}</span>" for tag in tags)
    return f"""
    <section class="report-card">
        <div class="eyebrow">YOUR BEAUTY REPORT</div>
        <h2>오늘의 피부 관리 제안</h2>
        {f'<div class="report-tags">{tag_html}</div>' if tag_html else ''}
        <div class="report-summary">{summary}</div>
        <small>오늘 사진 · 날씨 · 7일 기록을 바탕으로 AI가 작성했어요. 의학적 진단이 아니에요.</small>
    </section>"""


def _source_link(url, label):
    # HTML 카드에서 계약이 제공한 HTTPS 링크만 클릭할 수 있게 표시합니다.
    try:
        parsed = urlsplit(url)
    except ValueError:
        return ""
    if parsed.scheme != "https" or not parsed.hostname:
        return ""
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'


def _render_source(source):
    # source 문자열의 출처 표기를 유지하고 그 안의 URL을 열 수 있게 만듭니다.
    parts = re.split(r"(https://[^\s)<>]+)", source)
    return "".join(
        (_source_link(part, part) or escape(part)) if index % 2 else escape(part)
        for index, part in enumerate(parts)
    )


URL_IN_TEXT = re.compile(r"\s*\(?(https://[^\s)<>]+)\)?")


def _split_source(source):
    # 계약의 source 문자열을 출처 이름과 링크로 나눠 화면에 깔끔하게 표시합니다.
    match = URL_IN_TEXT.search(source)
    name = URL_IN_TEXT.sub("", source).strip()
    return name, (match.group(1) if match else "")


def _link_button(url, label):
    # HTTPS 링크만 작은 버튼 형태로 표시합니다.
    link = _source_link(url, label)
    return link.replace("<a ", '<a class="ingredient-link" ', 1) if link else ""


def render_live_ingredients(ingredients):
    # 실제 성분 추천 결과를 미리보기 디자인(추천 카드 + 주의 카드)에 맞춰 넣습니다.
    recommend_items, source_names = [], set()
    for item in ingredients["recommend"]:
        source_name, source_url = _split_source(item["source"])
        source_names.add(source_name)
        links = _link_button(item["oliveyoung_url"], "올리브영 검색") + _link_button(source_url, "성분 근거")
        recommend_items.append(f"""
            <div class="ingredient-item">
                <div class="ingredient-icon">{icon('leaf')}</div>
                <div class="ingredient-info">
                    <strong>{escape(item['name'])}</strong>
                    <p>{escape(item['reason'])}</p>
                    <div class="ingredient-links">{links}</div>
                </div>
            </div>""")
    recommend_body = "".join(recommend_items) or '<p class="muted">오늘 추천할 성분이 없어요.</p>'
    sources = " · ".join(sorted(name for name in source_names if name)) or "식약처 화장품 원료성분정보, KBeauty Verified™"
    recommend_html = f"""
        <section class="olive-card">
            <div class="card-heading"><h2>나에게 맞는 성분</h2></div>
            {recommend_body}
            <details class="reason-details">
                <summary>성분 추천 근거 및 출처</summary>
                <p class="muted">출처 · {escape(sources)}. 공식 기록 기반이며 의학적 조언이 아니에요.</p>
            </details>
        </section>"""

    avoid_items = []
    for item in ingredients["avoid"]:
        link = _link_button(item.get("source_url", ""), "제품 성분 보기")
        avoid_items.append(f"""
            <div class="caution-content">
                <strong>{escape(item['name'])}</strong>
                <p>{escape(item['reason'])}</p>
                <div class="ingredient-links">{link}</div>
            </div>""")
    avoid_body = "".join(avoid_items) or '<div class="caution-content"><p>7일 기록에서 의심 제품이 없어 피할 성분이 확인되지 않았어요.</p></div>'
    avoid_html = f"""
        <section class="caution-card">
            <div class="caution-heading">{icon('alert')}<h2>주의 성분</h2></div>
            {avoid_body}
            <p class="muted">출처 · KBeauty Verified™ — 공식 기록 기반이며 안전성 등급이나 의학적 조언이 아님</p>
        </section>"""
    return recommend_html + avoid_html


def render_product_cards(records):
    # 7일 CSV에 기록된 제품 목록으로 기록표와 화장대 카드를 함께 만듭니다.
    use_by_day = [
        {name.strip() for name in text.split("|") if name.strip()}
        for text in records["products"].fillna("").astype(str)
    ]
    products = sorted(set().union(*use_by_day))
    days = "".join(f"<span>{day.day}</span>" for day in records["date"])
    history = [f'<div class="product-row product-days"><span></span>{days}</div>']
    cosmetics = []
    for index, product in enumerate(products, start=1):
        name = escape(product)
        dots = "".join(
            f'<span class="product-dot {"used" if product in entries else ""}" title="{"사용" if product in entries else "미사용"}"></span>'
            for entries in use_by_day
        )
        history.append(f'<div class="product-row"><span>{name}</span>{dots}</div>')
        count = sum(product in entries for entries in use_by_day)
        cosmetics.append(f'<div class="cosmetic-item"><div class="cosmetic-number">{index:02d}</div><div class="ingredient-info"><strong>{name}</strong></div><span class="tag">{count}일 사용</span></div>')

    if not products:
        message = '<p class="muted">CSV에 기록된 제품이 없어요.</p>'
        history, cosmetics = [message], [message]

    history_html = f'<section class="olive-card"><div class="card-heading"><h2>제품 사용 기록</h2></div>{"".join(history)}</section>'
    cosmetics_html = f'<section class="olive-card"><div class="card-heading"><h2>나의 사용 제품</h2><span>{len(products)}개</span></div>{"".join(cosmetics)}</section>'
    return history_html, cosmetics_html
