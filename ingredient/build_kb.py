"""
3~4단계: 핵심 성분 지식베이스 만들기
- KBeauty Verified(KBV) + 식약처 화장품 원료성분정보를 합쳐서 data/ingredients.json 저장
- KBV, 식약처 둘 다 찾은 성분만 건너뛰고, 실패한 성분은 다시 시도
"""
import os
import json
import time
import requests
from dotenv import load_dotenv

load_dotenv()
MFDS_KEY = os.getenv("DATA_GO_KR_KEY")
MFDS_URL = "https://apis.data.go.kr/1471000/CsmtcsIngdCpntInfoService01/getCsmtcsIngdCpntInfoService01"
KBV = "https://kbeautyverified.com/api/v1"
OUT_PATH = "data/ingredients.json"

# 성분 한글명(식약처 표준명) → 효과 분류 (우리가 정한 태그)
INGREDIENTS = {
    # 보습
    "글리세린": ["보습"],
    "하이알루로닉애씨드": ["보습"],          # 수정: 히알루로닉 → 하이알루로닉
    "소듐하이알루로네이트": ["보습"],
    "베타인": ["보습"],
    "부틸렌글라이콜": ["보습"],
    "판테놀": ["보습", "진정"],
    # 장벽
    "세라마이드엔피": ["장벽", "보습"],
    "콜레스테롤": ["장벽"],
    "스쿠알란": ["장벽", "보습"],
    # 진정
    "병풀추출물": ["진정"],
    "마데카소사이드": ["진정"],
    "아시아티코사이드": ["진정"],
    "알란토인": ["진정"],
    "알로에베라잎추출물": ["진정", "보습"],
    "녹차추출물": ["진정", "항산화"],
    # 피지·트러블
    "살리실릭애씨드": ["피지·트러블", "각질"],
    "아젤라익애씨드": ["피지·트러블", "진정"],
    "징크피씨에이": ["피지·트러블"],
    "티트리잎오일": ["피지·트러블"],
    # 각질
    "글라이콜릭애씨드": ["각질"],
    "락틱애씨드": ["각질"],
    "글루코노락톤": ["각질"],
    # 미백·색소
    "나이아신아마이드": ["미백", "피지·트러블"],
    "알부틴": ["미백"],
    "아스코빅애씨드": ["미백", "항산화"],
    "아스코빌글루코사이드": ["미백"],
    # 주름·항산화
    "레티놀": ["주름"],
    "아데노신": ["주름"],
    "토코페롤": ["항산화"],
    # 자외선 차단
    "징크옥사이드": ["자외선차단"],
    "티타늄디옥사이드": ["자외선차단"],
    "에칠헥실메톡시신나메이트": ["자외선차단"],  # 수정: 에틸 → 에칠
    # 주의 (자극 가능·향료 알레르기)
    "향료": ["주의"],
    "변성알코올": ["주의"],
    "리날룰": ["주의"],
    "리모넨": ["주의"],
    "시트로넬올": ["주의"],
    "제라니올": ["주의"],
    "유제놀": ["주의"],
    "벤질알코올": ["주의"],
}

# 이름을 바꿔서 이제 안 쓰는 옛 항목
OLD_NAMES = ["히알루로닉애씨드", "에틸헥실메톡시신나메이트"]


def get_kbv(name):
    """KBV에서 한글명으로 검색 → 상세 정보 반환 (없으면 None)"""
    r = requests.get(f"{KBV}/ingredients", params={"q": name}, timeout=10)
    results = r.json().get("ingredients", [])
    time.sleep(2.1)  # 분당 30회 제한
    if not results:
        return None
    # 한글명이 정확히 같은 것 우선, 없으면 첫 번째
    hit = next((x for x in results if x.get("korean") == name), results[0])
    d = requests.get(f"{KBV}/ingredients/{hit['slug']}", timeout=10).json()
    time.sleep(2.1)
    return {
        "inci": d.get("inci"),
        "korean": d.get("korean"),
        "functions": d.get("functions", []),
        "korea_functional": [x.get("use") for x in d.get("korea_functional_ingredient") or []],
        "eu_fragrance_allergen": d.get("eu_fragrance_allergen"),
        "uv_filter": d.get("uv_filter"),
        "url": d.get("url"),
    }


def get_mfds(name):
    """식약처 API에서 한글 표준명으로 조회 → 정의 반환 (없으면 None)"""
    params = {"serviceKey": MFDS_KEY, "type": "json", "pageNo": 1,
              "numOfRows": 10, "INGR_KOR_NAME": name}
    r = requests.get(MFDS_URL, params=params, timeout=10)
    items = r.json().get("body", {}).get("items") or []
    if not items:
        return None
    # 부분 일치로 여러 개가 나오므로 이름이 정확히 같은 것 우선
    hit = next((x for x in items if x.get("INGR_KOR_NAME") == name), items[0])
    return {
        "kor_name": hit.get("INGR_KOR_NAME"),
        "eng_name": hit.get("INGR_ENG_NAME"),
        "definition": hit.get("ORIGIN_MAJOR_KOR_NAME"),
        "synonym": hit.get("INGR_SYNONYM"),
    }


def save(kb):
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(kb, f, ensure_ascii=False, indent=2)


def main():
    os.makedirs("data", exist_ok=True)
    # 이미 만든 파일이 있으면 불러와서 이어서 작업
    kb = {}
    if os.path.exists(OUT_PATH):
        with open(OUT_PATH, encoding="utf-8") as f:
            kb = json.load(f)

    # 이름을 바꾼 옛 항목 삭제
    for old in OLD_NAMES:
        kb.pop(old, None)

    for name, cats in INGREDIENTS.items():
        # KBV, 식약처 둘 다 찾은 성분만 건너뜀
        if name in kb and kb[name]["kbv"] and kb[name]["mfds"]:
            print(f"건너뜀: {name}")
            continue
        try:
            kbv = get_kbv(name)
            mfds = get_mfds(name)
            # 식약처에서 못 찾았고, KBV가 다른 한글명을 알려주면 그걸로 재시도
            if not mfds and kbv and kbv.get("korean") and kbv["korean"] != name:
                mfds = get_mfds(kbv["korean"])
        except Exception as e:
            print(f"❌ {name} 에러: {e}")
            continue
        kb[name] = {"name": name, "categories": cats, "kbv": kbv, "mfds": mfds}
        print(f"✅ {name} | KBV: {'O' if kbv else 'X'} | 식약처: {'O' if mfds else 'X'}")
        save(kb)  # 하나 받을 때마다 저장 (중간에 끊겨도 안전)

    save(kb)

    # 요약
    no_kbv = [k for k, v in kb.items() if not v["kbv"]]
    no_mfds = [k for k, v in kb.items() if not v["mfds"]]
    print(f"\n총 {len(kb)}개 저장")
    print("KBV에서 못 찾은 성분:", no_kbv)
    print("식약처에서 못 찾은 성분:", no_mfds)


if __name__ == "__main__":
    main()