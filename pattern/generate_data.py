import numpy as np
import pandas as pd
import os

# 실행할 때마다 같은 가상 데이터 생성
np.random.seed(42)

# ==========================================
# 현서님과 확정한 실제 화장품 9개
# 제품명 변경 금지
# ==========================================

products = [
    "라운드랩 1025 독도 토너",
    "토리든 다이브인 저분자 히알루론산 세럼",
    "에스트라 아토베리어365 크림",
    "아누아 어성초 77 수딩 토너",
    "코스알엑스 살리실산 데일리 젠틀 클렌저",
    "이니스프리 레티놀 시카 앰플",
    "라운드랩 자작나무 수분 선세럼",
    "구달 청귤 비타C 잡티케어 선세럼",
    "넘버즈인 3번 각질 토너패드"
]

# 7일간의 날짜 생성
dates = pd.date_range("2026-11-20", periods=7)

# CSV 저장 폴더
data_dir = os.path.join(
    os.path.dirname(__file__), "..", "data"
)

# 시나리오 5개 생성
for scenario in ["S1", "S2", "S3", "S4", "S5"]:

    daily_products = []

    # 7일간 사용할 기본 화장품 구성
    for i in range(7):

        # 매일 사용하는 기본 제품 4개
        day_products = [
            products[0],  # 독도 토너
            products[1],  # 토리든 세럼
            products[2],  # 에스트라 크림
            products[6]   # 라운드랩 선세럼
        ]

        # 일부 날짜에는 진정 토너 또는 앰플 사용
        # 원인 제품과 사용 날짜가 완전히 겹치지 않게 설정
        if i in [2, 6]:
            day_products[0] = products[3]

        if i in [1, 6]:
            day_products[1] = products[5]

        daily_products.append("|".join(day_products))

    # 기본 7일 데이터 생성
    df = pd.DataFrame({
        "scenario_id": [scenario] * 7,
        "date": dates.strftime("%Y-%m-%d"),
        "products": daily_products,

        # 기본 날씨 데이터
        "temperature": np.random.uniform(8, 15, 7),
        "humidity": np.random.uniform(40, 60, 7),
        "uv_index": np.random.uniform(1, 4, 7),
        "pm10": np.random.uniform(20, 50, 7),

        # 기본 피부 지표 7종
        "redness": np.random.uniform(0.15, 0.25, 7),
        "oiliness": np.random.uniform(0.30, 0.40, 7),
        "texture": np.random.uniform(0.20, 0.30, 7),
        "pores": np.random.uniform(0.25, 0.35, 7),
        "blemishes": np.random.uniform(0.10, 0.20, 7),
        "hydration": np.random.uniform(0.65, 0.80, 7),
        "pigment": np.random.uniform(0.15, 0.25, 7)
    })

    # ======================================
    # S1: 제품 트러블형
    # 넘버즈인 토너패드 3회 사용
    # ======================================

    if scenario == "S1":

        for i in [0, 2, 4]:

            # 넘버즈인 토너패드 사용
            df.loc[i, "products"] += "|" + products[8]

            # 다음 날 트러블 증가
            df.loc[i + 1, "blemishes"] += 0.45

    # ======================================
    # S2: 건조 민감형
    # ======================================

    elif scenario == "S2":

        for i in [1, 4]:

            # 습도 35% 미만
            df.loc[i, "humidity"] = 25

            # 다음 날 수분 감소 및 붉은기 증가
            df.loc[i + 1, "hydration"] -= 0.30
            df.loc[i + 1, "redness"] += 0.35

    # ======================================
    # S3: 자외선 민감형
    # ======================================

    elif scenario == "S3":

        for i in [1, 4]:

            # 자외선 지수 6 이상
            df.loc[i, "uv_index"] = 7

            # 다음 날 색소 및 붉은기 증가
            df.loc[i + 1, "pigment"] += 0.30
            df.loc[i + 1, "redness"] += 0.35

    # ======================================
    # S4: 미세먼지 민감형
    # ======================================

    elif scenario == "S4":

        for i in [1, 4]:

            # PM10 81 이상
            df.loc[i, "pm10"] = 100

            # 다음 날 트러블 증가
            df.loc[i + 1, "blemishes"] += 0.40

    # ======================================
    # S5: 성분 공통형
    # 코스알엑스 클렌저 + 구달 선세럼
    # 공통 의심 성분: 리모넨
    # ======================================

    elif scenario == "S5":

        # 코스알엑스 클렌저 2회 사용
        for i in [0, 3]:

            df.loc[i, "products"] += "|" + products[4]

            # 다음 날 트러블 증가
            df.loc[i + 1, "blemishes"] += 0.35

        # 구달 선세럼 2회 사용
        for i in [1, 4]:

            # 기존 라운드랩 선세럼을
            # 구달 선세럼으로 교체
            df.loc[i, "products"] = (
                df.loc[i, "products"]
                .replace(products[6], products[7])
            )

            # 다음 날 트러블 추가 증가
            df.loc[i + 1, "blemishes"] += 0.65

    # ======================================
    # 피부 점수 범위 정리
    # ======================================

    skin_columns = [
        "redness",
        "oiliness",
        "texture",
        "pores",
        "blemishes",
        "hydration",
        "pigment"
    ]

    # 피부 점수를 0~1 사이로 제한
    df[skin_columns] = df[skin_columns].clip(0, 1)

    # 소수점 둘째 자리까지 정리
    df = df.round(2)

    # CSV 파일 저장
    file_path = os.path.join(
        data_dir, f"scenario_{scenario}.csv"
    )

    df.to_csv(
        file_path,
        index=False,
        encoding="utf-8-sig"
    )

    print(f"scenario_{scenario}.csv 재생성 완료")

print("최종 제품 9개 반영 및 가상 데이터 생성 완료!")