"""
11단계: 성공 기준 테스트
- 시나리오 3개로 recommend_ingredients 실행
- 모든 추천·주의 항목에 reason, source가 있는지 자동 확인
- 의심 제품 이름이 products.json에 없으면 경고 (아영 님 CSV 이름 확인용)
"""
import json
from ingredient.recommend import recommend_ingredients

with open("data/products.json", encoding="utf-8") as f:
    PRODUCT_NAMES = set(json.load(f).keys())

CASES = {
    "S1 제품 트러블형 (토너패드)": (
        {"suspect_products": ["넘버즈인 3번 각질 토너패드"], "sensitive_weather": []},
        {"symptoms": ["트러블", "볼 붉은기"]},
    ),
    "S3 자외선 민감형 (날씨만)": (
        {"suspect_products": [], "sensitive_weather": ["high_uv"]},
        {"symptoms": ["색소"]},
    ),
    "S5 성분 공통형 (리모넨)": (
        {"suspect_products": ["코스알엑스 살리실산 데일리 젠틀 클렌저", "구달 청귤 비타C 잡티케어 선세럼"],
         "sensitive_weather": ["low_humidity"]},
        {"symptoms": ["건조함", "트러블"]},
    ),
}

all_pass = True
for title, (pattern, skin) in CASES.items():
    print(f"\n===== {title} =====")

    # 의심 제품 이름 확인
    for p in pattern["suspect_products"]:
        if p not in PRODUCT_NAMES:
            print(f"  ⚠️ products.json에 없는 제품명: {p}")
            all_pass = False

    out = recommend_ingredients(pattern, skin)
    items = out["recommend"] + out["avoid"]
    missing = [x["name"] for x in items if not x.get("reason") or not x.get("source")]

    print(f"  추천 {len(out['recommend'])}개: {[x['name'] for x in out['recommend']]}")
    print(f"  주의 {len(out['avoid'])}개: {[x['name'] for x in out['avoid']]}")
    if missing:
        print(f"  ❌ 근거/출처 없는 항목: {missing}")
        all_pass = False
    else:
        print("  ✅ 모든 항목에 근거와 출처 있음")

print("\n" + ("🎉 전체 통과" if all_pass else "❌ 실패 항목 있음"))