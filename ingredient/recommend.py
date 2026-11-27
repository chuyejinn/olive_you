"""
6~9단계: recommend_ingredients(pattern, skin) → ingredient dict (공통 계약 형식)
- 추천 성분: 피부 증상 + 민감 날씨 → 효과 분류 → 성분 선택(규칙) → RAG 근거 + 올리브영 링크
- 주의 성분: 의심 제품 전성분에서 문제 성분 찾기 (여러 의심 제품에 공통이면 우선)
- 반환 형식은 공통 계약 그대로 (근거·출처 링크는 reason·source 문장 안에 포함)
"""
import json
from urllib.parse import quote

from ingredient.rag import get_ingredient_doc

PRODUCTS_PATH = "data/products.json"

# ⚠️ 올리브영 사이트에서 직접 검색해보고 주소창 형식이 다르면 이 줄만 고치기
OLIVEYOUNG_SEARCH = "https://www.oliveyoung.co.kr/store/search/getSearchMain.do?query="

# 올리브영 검색용 이름 (표준명 → 실제로 많이 검색하는 이름)
SEARCH_NAME = {
    "하이알루로닉애씨드": "히알루론산",
    "세라마이드엔피": "세라마이드",
    "병풀추출물": "시카",
    "징크피씨에이": "징크",
    "아젤라익애씨드": "아젤라익산",
    "아스코빌글루코사이드": "비타민C",
    "징크옥사이드": "무기자차 선크림",
    "티타늄디옥사이드": "무기자차 선크림",
    "녹차추출물": "녹차",
}

# 피부 증상 키워드 → 필요한 효과 분류
SYMPTOM_TO_CATEGORY = {
    "붉은기": ["진정"],
    "건조": ["보습", "장벽"],
    "유분": ["피지·트러블"],
    "트러블": ["피지·트러블", "진정"],
    "모공": ["피지·트러블"],
    "피부결": ["보습"],
    "색소": ["미백"],
}

# 민감 날씨 조건 → 필요한 효과 분류
WEATHER_TO_CATEGORY = {
    "low_humidity": ["보습", "장벽"],
    "high_uv": ["자외선차단", "항산화"],
    "high_pm": ["진정", "항산화"],
    "cold": ["장벽", "보습"],
}
WEATHER_KOR = {"low_humidity": "건조한 날씨", "high_uv": "자외선 높은 날", "high_pm": "미세먼지 나쁜 날", "cold": "추운 날씨"}

# 분류별 추천 우선순위 (순하고 대표적인 성분 먼저)
CATEGORY_PICKS = {
    "보습": ["하이알루로닉애씨드", "판테놀", "글리세린"],
    "장벽": ["세라마이드엔피", "스쿠알란", "콜레스테롤"],
    "진정": ["병풀추출물", "마데카소사이드", "알란토인"],
    "피지·트러블": ["나이아신아마이드", "징크피씨에이", "아젤라익애씨드"],
    "미백": ["나이아신아마이드", "아스코빌글루코사이드", "알부틴"],
    "자외선차단": ["징크옥사이드", "티타늄디옥사이드"],
    "항산화": ["토코페롤", "녹차추출물"],
}
# 붉은기가 있을 때는 추천하지 않을 자극 가능 성분
IRRITATING = {"레티놀", "살리실릭애씨드", "글라이콜릭애씨드", "락틱애씨드", "아스코빅애씨드"}

# 제품 전성분(영문) → 주의 성분 한글명
CAUTION = {
    "fragrance": "향료", "parfum": "향료", "aroma": "향료",
    "alcohol denat.": "변성알코올", "alcohol": "알코올",
    "linalool": "리날룰", "limonene": "리모넨", "citronellol": "시트로넬올",
    "geraniol": "제라니올", "eugenol": "유제놀", "benzyl alcohol": "벤질알코올",
    "citral": "시트랄",
}
CAUTION_REASON = {
    "향료": "향을 내는 성분으로 예민한 피부에 자극이 될 수 있음",
    "변성알코올": "알코올 계열로 건조함이나 자극을 줄 수 있음",
    "알코올": "알코올 계열로 건조함이나 자극을 줄 수 있음",
}
DEFAULT_CAUTION_REASON = "향료 알레르기 유발 성분으로 표시 대상"
KBV_NOTICE = "KBeauty Verified™ — 공식 기록 기반이며 안전성 등급이나 의학적 조언이 아님"

MAX_RECOMMEND = 5


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _categories_needed(pattern, skin):
    """증상·민감 날씨에서 필요한 효과 분류와 그 이유를 순서대로 모으기"""
    needed = []  # (분류, 이유)
    for sym in skin.get("symptoms", []):
        for key, cats in SYMPTOM_TO_CATEGORY.items():
            if key in sym:
                needed += [(c, f"오늘 피부 상태: {sym}") for c in cats]
    for w in pattern.get("sensitive_weather", []):
        needed += [(c, f"{WEATHER_KOR.get(w, w)}에 피부가 나빠지는 개인 패턴") for c in WEATHER_TO_CATEGORY.get(w, [])]
    return needed


def _recommend(pattern, skin, avoid_names):
    """추천 성분 (내부 형식: evidence, source_url, category 포함)"""
    has_redness = any("붉은기" in s for s in skin.get("symptoms", []))
    picked = []
    reasons = {}     # 성분 → {"피부": [...], "패턴": [...]}
    picked_cat = {}  # 성분 → 추천하게 된 효과 분류 (근거 설명용)
    for cat, reason in _categories_needed(pattern, skin):
        for name in CATEGORY_PICKS.get(cat, []):
            if name in avoid_names or (has_redness and name in IRRITATING):
                continue
            if name not in picked:
                picked.append(name)
                picked_cat[name] = cat
            r = reasons.setdefault(name, {"피부": [], "패턴": []})
            if reason.startswith("오늘 피부 상태: "):
                sym = reason.replace("오늘 피부 상태: ", "")
                if sym not in r["피부"]:
                    r["피부"].append(sym)
            elif reason not in r["패턴"]:
                r["패턴"].append(reason)
            break  # 분류마다 1개씩
    picked = picked[:MAX_RECOMMEND]

    result = []
    for name in picked:
        r = reasons[name]
        parts = []
        if r["피부"]:
            parts.append(f"오늘 피부 상태({', '.join(r['피부'])})")
        parts += r["패턴"]

        doc = get_ingredient_doc(name)  # RAG 근거 문서
        meta = doc.metadata if doc else {}
        result.append({
            "name": name,
            "reason": " + ".join(parts),
            "category": picked_cat[name],
            "evidence": doc.page_content if doc else "",
            "source": "식약처 화장품 원료성분정보, KBeauty Verified™",
            "source_url": meta.get("kbv_url", ""),
            "oliveyoung_url": OLIVEYOUNG_SEARCH + quote(SEARCH_NAME.get(name, name)),
        })
    return result


def _avoid(pattern):
    """주의 성분 (내부 형식: inci 포함)"""
    products = _load(PRODUCTS_PATH)
    suspects = [p for p in pattern.get("suspect_products", []) if products.get(p)]

    found = {}  # 주의 성분 → 들어있는 의심 제품 목록
    for prod_name in suspects:
        prod = products[prod_name]
        for ing in prod["ingredient_list"]:
            kor = CAUTION.get(ing.lower())
            if kor:
                found.setdefault(kor, {"products": [], "inci": ing, "urls": []})
                if prod_name not in found[kor]["products"]:
                    found[kor]["products"].append(prod_name)
                    found[kor]["urls"].append(prod["url"])

    # 여러 의심 제품에 공통으로 들어간 성분이 먼저 오도록 정렬
    ordered = sorted(found.items(), key=lambda x: -len(x[1]["products"]))
    result = []
    for kor, info in ordered:
        prods = info["products"]
        if len(prods) >= 2:
            where = f"의심 제품 {', '.join(prods)}에 공통으로 포함"
        else:
            where = f"의심 제품 {prods[0]}에 포함"
        result.append({
            "name": kor,
            "inci": info["inci"],
            "reason": f"{where}. {CAUTION_REASON.get(kor, DEFAULT_CAUTION_REASON)}",
            "source_url": info["urls"][0],
        })
    return result


def _short_evidence(evidence, category=None):
    """RAG 근거 문서에서 추천 이유에 맞는 '○○ 설명:' 줄의 첫 문장만 뽑기"""
    lines = evidence.splitlines()
    if category:
        for line in lines:
            if line.startswith(f"{category} 설명:"):
                return line.split("설명:", 1)[1].strip().split(". ")[0].rstrip(".")
    for line in lines:
        if "설명:" in line:
            return line.split("설명:", 1)[1].strip().split(". ")[0].rstrip(".")
    return ""


def _to_contract(recommend, avoid):
    """공통 계약 형식으로 변환 (계약에 없는 키는 reason·source 문장 안에 담기)"""
    rec_out = []
    for r in recommend:
        ev = _short_evidence(r.get("evidence", ""), r.get("category"))
        src = r["source"] + (f" ({r['source_url']})" if r.get("source_url") else "")
        rec_out.append({
            "name": r["name"],
            "reason": f"{r['reason']} → {ev}" if ev else r["reason"],
            "source": src,
            "oliveyoung_url": r["oliveyoung_url"],
        })
    avoid_out = []
    for a in avoid:
        avoid_out.append({
            "name": f"{a['name']}({a['inci']})",
            "reason": a["reason"],
            "source": KBV_NOTICE,
            "source_url": a["source_url"],
        })
    return {"recommend": rec_out, "avoid": avoid_out}


def recommend_ingredients(pattern, skin):
    """공통 계약: pattern dict + skin dict → ingredient dict"""
    avoid = _avoid(pattern)
    avoid_names = {a["name"] for a in avoid}
    recommend = _recommend(pattern, skin, avoid_names)
    return _to_contract(recommend, avoid)


if __name__ == "__main__":
    # 목업으로 테스트: S5 성분 공통형 + 건조함·붉은기
    mock_pattern = {
        "bad_days": ["2026-11-22", "2026-11-25"],
        "suspect_products": ["코스알엑스 살리실산 데일리 젠틀 클렌저", "구달 청귤 비타C 잡티케어 선세럼"],
        "sensitive_weather": ["low_humidity"],
        "evidence": ["두 제품을 쓴 다음 날 트러블 점수가 평균 0.25 높았음 (2회 중 2회)"],
    }
    mock_skin = {
        "scores": {"redness": 0.65, "oiliness": 0.3, "texture": 0.4, "pores": 0.4,
                   "blemishes": 0.55, "hydration": 0.35, "pigment": 0.2},
        "symptoms": ["볼 붉은기", "건조함", "트러블"],
    }

    out = recommend_ingredients(mock_pattern, mock_skin)

    # 공통 계약 키 확인
    assert set(out) == {"recommend", "avoid"}
    assert all(set(r) == {"name", "reason", "source", "oliveyoung_url"} for r in out["recommend"])
    assert all(set(a) == {"name", "reason", "source", "source_url"} for a in out["avoid"])
    print("✅ 공통 계약 형식 일치\n")

    print("✅ 추천 성분")
    for r in out["recommend"]:
        print(f"  - {r['name']}: {r['reason']}")
        print(f"    출처: {r['source']}")
        print(f"    올리브영: {r['oliveyoung_url']}")
    print("\n⚠️ 주의 성분")
    for a in out["avoid"]:
        print(f"  - {a['name']}: {a['reason']}")

    # 목업 파일로 저장 (웅섭 님 공유용)
    with open("data/mock_ingredients.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("\n저장 → data/mock_ingredients.json")