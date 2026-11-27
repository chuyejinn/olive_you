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


def render_live_ingredients(ingredients):
    # 실제 성분 추천 결과를 팀 디자인의 추천·주의 카드에 넣습니다.
    sections = []
    for key, title, card, link_key, link_label in (
        ("recommend", "나에게 맞는 성분", "olive-card", "oliveyoung_url", "올리브영 검색"),
        ("avoid", "주의 성분", "caution-card", "source_url", "제품 출처"),
    ):
        items = []
        for item in ingredients[key]:
            link = _source_link(item[link_key], link_label)
            items.append(f"""
                <div class="ingredient-item">
                    <div class="ingredient-icon">{icon('leaf' if key == 'recommend' else 'alert')}</div>
                    <div class="ingredient-info">
                        <strong>{escape(item['name'])}</strong>
                        <p>{escape(item['reason'])}</p>
                        <p class="muted">출처 · {_render_source(item['source'])}</p>
                        <p>{link}</p>
                    </div>
                </div>""")
        body = "".join(items) or '<p class="muted">해당 성분이 없어요.</p>'
        sections.append(f'<section class="{card}"><div class="card-heading"><h2>{title}</h2></div>{body}</section>')
    return "".join(sections)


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
