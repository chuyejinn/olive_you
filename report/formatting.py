def format_ingredients(ingredients):
    """팀 성분 함수가 반환한 문구와 링크를 마크다운으로 표시합니다."""
    lines = ["## 추천·주의 성분"]

    for title, group in (("추천 성분", "recommend"), ("주의 성분", "avoid")):
        lines.extend(["", f"### {title}"])
        items = ingredients[group]
        if not items:
            lines.append("이 결과에 해당하는 성분이 없어요.")
        for item in items:
            lines.append(f"- **{item['name']}**")
            lines.append(f"  - 이유 · {item['reason']}")
            # KBV 출처명과 해당 URL은 계약에 있는 값을 그대로 사용합니다.
            source = item["source"]
            if group == "avoid" and item["source_url"]:
                source += f" ([제품 출처]({item['source_url']}))"
            lines.append(f"  - 출처 · {source}")

    lines.extend(["", "## 올리브영 검색 링크"])
    if not ingredients["recommend"]:
        lines.append("표시할 검색 링크가 없어요.")
    for item in ingredients["recommend"]:
        lines.append(f"- [{item['name']}]({item['oliveyoung_url']})")
    return "\n".join(lines)


def format_fallback(pattern, skin, weather, routine, ingredients):
    """리포트 API가 실패한 경우 팀 분석 결과로 간단한 리포트를 만듭니다."""
    lines = [
        "# 오늘 하루 뷰티 리포트",
        "자동 작성 대신 분석 결과를 요약했어요.",
        "",
        "## 오늘 피부 상태 요약",
        f"- 위치 · {weather['location']}",
    ]
    if skin["symptoms"]:
        lines.append(f"- 피부 상태 · {', '.join(skin['symptoms'])}")
    lines.extend(f"- 7일 기록 · {item}" for item in pattern["evidence"])

    for title, key in (("아침", "morning"), ("낮", "daytime"), ("저녁", "evening")):
        lines.extend(["", f"## {title} 루틴"])
        lines.extend(f"- {item}" for item in routine[key])

    lines.extend(["", format_ingredients(ingredients)])
    return "\n".join(lines)
