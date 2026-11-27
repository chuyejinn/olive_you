import pandas as pd
import matplotlib.pyplot as plt
import os

# 그래프에서 한글이 깨지지 않도록 설정
# 윈도우의 맑은 고딕 폰트 사용
plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

# CSV 파일이 들어 있는 data 폴더 경로
data_dir = os.path.join(
    os.path.dirname(__file__), "..", "data"
)

# 피부 지표 7종과 한글 이름
skin_columns = {
    "redness": "붉은기",
    "oiliness": "유분",
    "texture": "피부결",
    "pores": "모공",
    "blemishes": "트러블",
    "hydration": "수분",
    "pigment": "색소"
}

# 시나리오별 한글 이름
scenarios = {
    "S1": "제품 트러블형",
    "S2": "건조 민감형",
    "S3": "자외선 민감형",
    "S4": "미세먼지 민감형",
    "S5": "성분 공통형"
}

# 시나리오 5개를 하나씩 확인
for scenario, name in scenarios.items():

    # CSV 파일 읽기
    file_path = os.path.join(
        data_dir, f"scenario_{scenario}.csv"
    )

    df = pd.read_csv(file_path)

    # 데이터 확인
    print(f"\n===== {scenario} {name} =====")

    # 데이터의 행과 열 개수 확인
    print("데이터 크기:", df.shape)

    # 결측치(비어 있는 값) 개수 확인
    print("결측치 개수:", df.isnull().sum().sum())

    # 7일간 피부 지표 출력
    print(df[["date"] + list(skin_columns.keys())])

    # 그래프 크기 설정
    plt.figure(figsize=(12, 6))

    # 피부 지표 7개를 선 그래프로 표시
    for column, label in skin_columns.items():

        plt.plot(
            df["date"],
            df[column],
            marker="o",
            label=label
        )

    # 그래프 제목 및 축 이름
    plt.title(f"{scenario} - {name}")
    plt.xlabel("날짜")
    plt.ylabel("피부 상태 점수")

    # 피부 점수 범위를 0~1로 설정
    plt.ylim(0, 1)

    # 범례 및 격자 표시
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    # 그래프를 PNG 이미지로 저장
    graph_path = os.path.join(
        data_dir, f"graph_{scenario}.png"
    )

    plt.savefig(graph_path, dpi=150)

    # 그래프 닫기
    plt.close()

    print(f"graph_{scenario}.png 저장 완료")

print("\nEDA 및 그래프 생성 완료!")