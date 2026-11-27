"""
5단계: 성분 지식베이스 RAG
- data/ingredients.json → 성분별 한국어 문서 → OpenAI 임베딩 → Chroma 저장
- build_vectorstore(): 처음 한 번 실행해서 DB 만들기 (다시 실행하면 새로 만듦)
- search_ingredients(query): 질문과 관련된 성분 문서 검색
- get_ingredient_doc(name): 성분 이름으로 근거 문서 가져오기 (6단계에서 사용)
"""
import os
import json
import shutil
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma

load_dotenv()
KB_PATH = "data/ingredients.json"
DB_DIR = "data/chroma_ingredients"
EMBED_MODEL = "text-embedding-3-small"

# 효과 분류별 설명 + 관련 피부 고민 키워드 (검색 품질 개선용)
CATEGORY_DESC = {
    "보습": "피부에 수분을 공급하고 붙잡아 주는 성분. 건조함, 당김, 각질 들뜸, 속건조, 겨울철 건조한 날씨에 많이 쓰인다.",
    "장벽": "피부 장벽을 채워 수분 손실을 줄이는 성분. 건조하고 예민한 피부, 장벽 손상, 당김에 많이 쓰인다.",
    "진정": "자극받은 피부를 진정시키는 성분. 붉은기, 홍조, 화끈거림, 예민함, 트러블 후 자극에 많이 쓰인다.",
    "피지·트러블": "피지와 트러블 관리에 쓰이는 성분. 유분 과다, 번들거림, 여드름, 뾰루지, 모공 막힘, 미세먼지 많은 날 트러블에 쓰인다.",
    "각질": "묵은 각질을 정리하는 성분. 피부결 거칠음, 각질, 모공, 칙칙함에 쓰이며 자극이 될 수 있어 사용 빈도 조절이 필요하다.",
    "미백": "피부 톤과 색소 관리에 쓰이는 성분. 잡티, 기미, 색소침착, 칙칙함, 자외선 노출 후 관리에 쓰인다.",
    "주름": "주름 개선 기능성으로 쓰이는 성분. 탄력 저하, 잔주름 관리에 쓰인다.",
    "항산화": "산화 스트레스로부터 피부를 보호하는 데 쓰이는 성분. 자외선, 미세먼지 같은 외부 자극이 많은 날에 쓰인다.",
    "자외선차단": "자외선을 차단하는 선크림 성분. 자외선 지수가 높은 날, 야외 활동, 색소침착 예방에 쓰인다.",
    "주의": "자극이나 알레르기를 일으킬 수 있어 예민한 피부는 주의가 필요한 성분. 향료, 알코올 계열, 알레르기 유발 착향제 성분.",
}


def make_text(item):
    """성분 하나를 사람이 읽는 한국어 설명 문서로 만들기"""
    kbv = item.get("kbv") or {}
    mfds = item.get("mfds") or {}
    lines = [
        f"성분명: {item['name']} ({kbv.get('inci') or mfds.get('eng_name')})",
        f"효과 분류: {', '.join(item['categories'])}",
    ]
    # 효과 분류별 설명 추가 (피부 고민 키워드로 검색되게)
    for cat in item["categories"]:
        lines.append(f"{cat} 설명: {CATEGORY_DESC.get(cat, '')}")
    if kbv.get("functions"):
        lines.append(f"화장품 내 기능: {', '.join(kbv['functions'])}")
    if kbv.get("korea_functional"):
        lines.append(f"한국 기능성 원료 용도: {', '.join(kbv['korea_functional'])}")
    if kbv.get("eu_fragrance_allergen"):
        lines.append("주의: EU 기준 향료 알레르기 유발 성분으로 표시됨")
    if kbv.get("uv_filter"):
        lines.append("자외선 차단 성분")
    if mfds.get("definition"):
        lines.append(f"식약처 정의: {mfds['definition']}")
    if mfds.get("eng_name"):
        lines.append(f"영문 표기(별칭 포함): {mfds['eng_name']}")
    return "\n".join(lines)


def build_vectorstore():
    """ingredients.json으로 Chroma DB를 새로 만들기 (기존 DB는 지우고 다시 생성)"""
    with open(KB_PATH, encoding="utf-8") as f:
        kb = json.load(f)

    docs = []
    for name, item in kb.items():
        kbv = item.get("kbv") or {}
        docs.append(Document(
            page_content=make_text(item),
            metadata={
                "name": name,
                "inci": kbv.get("inci") or "",
                "categories": ", ".join(item["categories"]),  # Chroma 메타데이터는 문자열로
                "kbv_url": kbv.get("url") or "",
            },
        ))

    # 다시 실행할 때 문서가 중복으로 쌓이지 않게 기존 DB 삭제
    if os.path.exists(DB_DIR):
        shutil.rmtree(DB_DIR)

    db = Chroma.from_documents(
        documents=docs,
        embedding=OpenAIEmbeddings(model=EMBED_MODEL),
        persist_directory=DB_DIR,
    )
    print(f"✅ 문서 {len(docs)}개 저장 완료 → {DB_DIR}")
    return db


def load_vectorstore():
    """이미 만든 Chroma DB 불러오기"""
    return Chroma(
        persist_directory=DB_DIR,
        embedding_function=OpenAIEmbeddings(model=EMBED_MODEL),
    )


def search_ingredients(query, k=3):
    """질문과 관련된 성분 문서 k개 검색"""
    db = load_vectorstore()
    return db.similarity_search(query, k=k)


def get_ingredient_doc(name):
    """성분 이름으로 근거 문서 1개 가져오기 (메타데이터로 정확히 찾고, 없으면 검색)"""
    db = load_vectorstore()
    found = db.get(where={"name": name})
    if found["documents"]:
        return Document(page_content=found["documents"][0], metadata=found["metadatas"][0])
    results = db.similarity_search(name, k=1)
    return results[0] if results else None


if __name__ == "__main__":
    build_vectorstore()

    # 검색 테스트 (개선 전 결과와 비교해보기)
    tests = [
        "건조하고 당기는 피부에 좋은 보습 성분",
        "붉은기를 진정시키는 성분",
        "트러블과 피지가 많을 때",
        "향료 알레르기",
    ]
    for q in tests:
        print(f"\n🔎 {q}")
        for d in search_ingredients(q):
            print(f"  - {d.metadata['name']} ({d.metadata['categories']})")

    # 이름으로 근거 문서 가져오기 테스트
    print("\n📄 근거 문서 예시 (세라마이드엔피):")
    doc = get_ingredient_doc("세라마이드엔피")
    print(doc.page_content)
    print("KBV 링크:", doc.metadata["kbv_url"])