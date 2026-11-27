"""
2단계: 시나리오에 쓸 실제 제품을 KBV에서 확인하고 전성분 저장
- SLUG_OVERRIDE에 있는 제품은 정확한 slug로 바로 조회
- 나머지는 짧은 키워드로 검색해서, 이름에 must 단어가 있는 제품만 선택
"""
import json
import time
import requests

KBV = "https://kbeautyverified.com/api/v1"
OUT_PATH = "data/products.json"

# 한글명 → (검색어 후보들, 이름에 꼭 들어가야 할 단어)
PRODUCTS = {
    "라운드랩 1025 독도 토너": (["dokdo toner"], "toner"),
    "토리든 다이브인 저분자 히알루론산 세럼": (["dive in"], "hyaluronic acid serum"),
    "에스트라 아토베리어365 크림": (["atobarrier"], "cream"),
    "아누아 어성초 77 수딩 토너": (["heartleaf 77"], "toner"),
    "코스알엑스 살리실산 데일리 젠틀 클렌저": (["salicylic"], "cleanser"),
    "이니스프리 레티놀 시카 앰플": (["retinol cica"], "ampoule"),
    "라운드랩 자작나무 수분 선세럼": (["birch"], "sun serum"),
    "구달 청귤 비타C 잡티케어 선세럼": (["sun serum"], "vita c"),
    "넘버즈인 3번 각질 토너패드": (["no.3"], "toner pads"),
}

# 후보 목록에서 확인한 정확한 slug (검색 없이 바로 조회)
SLUG_OVERRIDE = {
    "라운드랩 1025 독도 토너": "round-lab-1025-dokdo-toner",
    "에스트라 아토베리어365 크림": "aestura-atobarrier-365-cream",
    "아누아 어성초 77 수딩 토너": "anua-heartleaf-77-soothing-toner",
    "코스알엑스 살리실산 데일리 젠틀 클렌저": "cosrx-salicylic-acid-daily-gentle-cleanser",
    "이니스프리 레티놀 시카 앰플": "innisfree-retinol-cica-repair-ampoule-30ml-50ml",
    "라운드랩 자작나무 수분 선세럼": "round-lab-birch-juice-moisturizing-sun-serum-spf-50",
    "구달 청귤 비타C 잡티케어 선세럼": "goodal-green-tangerine-vita-c-dark-spot-care-sun-serum",
    "넘버즈인 3번 각질 토너패드": "numbuzin-no-3-bifida-bakuchiol-exfoliating-toner-pads",
}


def get(url, **kw):
    r = requests.get(url, timeout=10, **kw)
    time.sleep(2.1)  # 분당 30회 제한
    return r.json()


def find_slug(queries, must):
    """검색어를 차례대로 시도해서, 이름에 must 단어가 들어간 제품의 slug 반환 (없으면 None)"""
    for q in queries:
        found = get(f"{KBV}/products", params={"q": q}).get("products", [])
        if not found:
            print(f"  · '{q}' → 결과 없음")
            continue
        match = [p for p in found if must.lower() in p["name"].lower()]
        if match:
            return match[0]["slug"]
        print(f"  · '{q}' → 후보는 있지만 '{must}'가 들어간 제품 없음")
    return None  # 조건에 맞는 제품이 없으면 엉뚱한 걸 고르지 않고 None


def main():
    result = {}
    for kor, (queries, must) in PRODUCTS.items():
        print(f"\n=== {kor} ===")
        slug = SLUG_OVERRIDE.get(kor) or find_slug(queries, must)
        if not slug:
            print("  ❌ 못 찾음 → 교체 필요")
            result[kor] = None
            continue

        d = get(f"{KBV}/products/{slug}")
        if not d.get("name"):
            print(f"  ❌ slug 조회 실패: {slug}")
            result[kor] = None
            continue
        ing_list = d.get("ingredient_list") or ""
        chk = requests.post(f"{KBV}/check", json={"ingredients": ing_list}, timeout=10).json() if ing_list else {}
        time.sleep(2.1)
        eu_flags = [x["name"] for x in chk.get("rules", {}).get("EU", {}).get("limits_or_conditions", [])]

        result[kor] = {
            "korean_name": kor,
            "brand": d.get("brand"),
            "name": d.get("name"),
            "category": d.get("category"),
            "slug": slug,
            "url": d.get("url"),
            "ingredient_list": [x.strip() for x in ing_list.split(",") if x.strip()],
            "ingredient_list_complete": d.get("ingredient_list_complete"),
            "eu_flagged": eu_flags,
        }
        print(f"  ✅ {d.get('brand')} | {d.get('name')} [{d.get('category')}]")
        print(f"     전성분 {len(result[kor]['ingredient_list'])}개")

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    ok = [k for k, v in result.items() if v]
    print(f"\n찾음 {len(ok)}개 / 못 찾음 {len(result) - len(ok)}개 → {OUT_PATH}")


if __name__ == "__main__":
    main()