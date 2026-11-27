import pandas as pd
import os
import json


# ==========================================
# 올리브 YOU - 7일 피부 패턴 분석
# 담당: 양아영
#
# 입력: 7일간의 피부 기록 CSV 파일 경로
# 출력: 팀 공통 계약 pattern dictionary
#
# 분석 방법:
# 1. 피부 악화일 찾기
# 2. 전날 화장품 및 날씨 연결
# 3. 악화일과 비악화일 비교
# 4. 반복 발생 횟수 및 악화 비율 계산
# 5. 원인 후보 상위 2개 선정
# ==========================================

def analyze_pattern(csv_path):

    # 피부 악화 판단 기준
    threshold = 0.20

    # 원인 후보 최소 반복 횟수
    min_count = 2

    # 원인 후보 최소 악화 비율
    min_rate = 0.80

    # 팀 공통 계약 JSON 형식
    pattern = {
        "bad_days": [],
        "suspect_products": [],
        "sensitive_weather": [],
        "evidence": []
    }

    # ============================
    # 1. CSV 데이터 불러오기
    # ============================

    df = pd.read_csv(csv_path)

    # 날짜 순서대로 정렬
    df = df.sort_values("date").reset_index(drop=True)

    # ============================
    # 2. 피부 악화일 찾기
    # ============================

    # 전체 피부 악화 점수 계산
    df["bad_score"] = (
        df["redness"]
        + df["blemishes"]
        + (1 - df["hydration"])
    ).round(2)

    # 전날 대비 전체 악화 점수 변화
    df["score_change"] = df["bad_score"].diff().round(2)

    # 개별 피부 지표 변화량 계산
    df["redness_change"] = df["redness"].diff().round(2)
    df["blemishes_change"] = df["blemishes"].diff().round(2)
    df["hydration_change"] = df["hydration"].diff().round(2)
    df["pigment_change"] = df["pigment"].diff().round(2)

    # 전체 점수 또는 개별 지표가 악화되면 True
    df["bad_day"] = (
        (df["score_change"] >= threshold)
        | (df["redness_change"] >= threshold)
        | (df["blemishes_change"] >= threshold)
        | (df["hydration_change"] <= -threshold)
        | (df["pigment_change"] >= threshold)
    )

    # 피부 악화 날짜 저장
    pattern["bad_days"] = df.loc[
        df["bad_day"], "date"
    ].tolist()

    # ============================
    # 3. 전날 화장품 데이터 연결
    # ============================

    # 제품별 사용 여부를 0과 1로 변환
    product_flags = df["products"].str.get_dummies(sep="|")

    # 전날 사용 제품으로 이동
    previous_products = (
        product_flags.shift(1).add_prefix("prev_")
    )

    # ============================
    # 4. 전날 날씨 데이터 연결
    # ============================

    # 팀 공통 날씨 기준값
    weather_flags = pd.DataFrame({
        "low_humidity": df["humidity"] < 35,
        "high_uv": df["uv_index"] >= 6,
        "high_pm": df["pm10"] >= 81,
        "cold": df["temperature"] < 5
    })

    # 날씨 조건을 숫자로 변환하고 전날로 이동
    previous_weather = (
        weather_flags.astype(int)
        .shift(1)
        .add_prefix("prev_")
    )

    # 피부 상태와 전날 데이터를 하나로 합치기
    result = pd.concat(
        [
            df[["date", "bad_score", "bad_day"]],
            previous_products,
            previous_weather
        ],
        axis=1
    )

    # 첫날은 전날 기록이 없으므로 제외
    result = result.iloc[1:].reset_index(drop=True)

    # ============================
    # 5. 악화일과 비악화일 구분
    # ============================

    # 피부가 나빠진 날
    bad_group = result[result["bad_day"] == True]

    # 피부가 나빠지지 않은 날
    normal_group = result[result["bad_day"] == False]

    # 비교할 데이터가 부족한 경우
    if bad_group.empty or normal_group.empty:

        pattern["evidence"].append(
            "피부 악화일과 비악화일을 비교할 데이터가 부족합니다."
        )

        return pattern

    # 분석 대상 컬럼
    cause_columns = (
        list(previous_products.columns)
        + list(previous_weather.columns)
    )

    # ============================
    # 6. 원인 후보 점수 계산
    # ============================

    # 악화일 전날 사용 및 노출 비율
    bad_mean = bad_group[cause_columns].mean()

    # 비악화일 전날 사용 및 노출 비율
    normal_mean = normal_group[cause_columns].mean()

    # 두 비율의 차이
    difference = bad_mean - normal_mean

    # 해당 조건 이후 피부 악화 발생 횟수
    bad_count = bad_group[cause_columns].sum()

    # 다음 날 피부 기록이 있는 전체 사용 및 노출 횟수
    total_count = result[cause_columns].sum()

    # 사용 또는 노출 후 악화 발생 비율
    # 0으로 나누는 오류 방지
    reaction_rate = (
        bad_count / total_count.replace(0, float("nan"))
    ).fillna(0)

    # 원인 후보 결과표 생성
    ranking = pd.DataFrame({
        "bad_mean": bad_mean,
        "normal_mean": normal_mean,
        "difference": difference,
        "bad_count": bad_count,
        "total_count": total_count,
        "reaction_rate": reaction_rate
    })

    # 비율 차이가 높은 순서대로 정렬
    # 동점일 경우 악화 비율이 높은 후보 우선
    ranking = ranking.sort_values(
        ["difference", "reaction_rate"],
        ascending=[False, False]
    )

    # ============================
    # 7. 주요 원인 후보 선정
    # ============================

    # 조건 1: 비율 차이가 양수
    # 조건 2: 최소 2회 악화 발생
    # 조건 3: 악화 발생 비율 80% 이상
    # 위 조건을 충족하는 상위 2개 선정
    top_causes = ranking[
        (ranking["difference"] > 0)
        & (ranking["bad_count"] >= min_count)
        & (ranking["reaction_rate"] >= min_rate)
    ].head(2)

    # 날씨 조건 한글 설명
    weather_names = {
        "low_humidity": "습도 35% 미만",
        "high_uv": "자외선 지수 6 이상",
        "high_pm": "미세먼지 PM10 81 이상",
        "cold": "기온 5℃ 미만"
    }

    # ============================
    # 8. 최종 분석 결과 만들기
    # ============================

    for cause, row in top_causes.iterrows():

        # 컬럼 이름에서 prev_ 제거
        name = cause.replace("prev_", "", 1)

        # 전체 사용 및 노출 횟수
        total = int(row["total_count"])

        # 피부 악화 횟수
        count = int(row["bad_count"])

        # 피부 악화 비율
        rate = row["reaction_rate"]

        # 악화일과 비악화일의 노출 비율 차이
        score = row["difference"]

        # 날씨 조건인 경우
        if cause in previous_weather.columns:

            pattern["sensitive_weather"].append(name)

            evidence = (
                f"{weather_names[name]} 조건에 노출된 "
                f"{total}회 중 {count}회 다음 날 피부가 악화됨 "
                f"(관찰된 악화 비율 {rate:.0%}, "
                f"노출 비율 차이 {score:.2f}). "
                f"피부 악화 원인 후보로 판단됨."
            )

        # 화장품인 경우
        else:

            pattern["suspect_products"].append(name)

            evidence = (
                f"{name} 사용 {total}회 중 {count}회 "
                f"다음 날 피부가 악화됨 "
                f"(관찰된 악화 비율 {rate:.0%}, "
                f"사용 비율 차이 {score:.2f}). "
                f"피부 악화 원인 후보로 판단됨."
            )

        # 분석 근거 저장
        pattern["evidence"].append(evidence)

    # 원인 후보를 찾지 못한 경우
    if top_causes.empty:

        pattern["evidence"].append(
            "현재 7일 기록에서는 반복적으로 나타나는 "
            "뚜렷한 피부 악화 원인 후보를 찾지 못했습니다."
        )

    # 최종 분석 결과 반환
    return pattern


# ==========================================
# 직접 실행할 때만 테스트 진행
# 다른 팀원이 import할 때는 실행하지 않음
# ==========================================

if __name__ == "__main__":

    # CSV 파일 저장 위치
    data_dir = os.path.join(
        os.path.dirname(__file__), "..", "data"
    )

    # 시나리오 5개 테스트
    for scenario in ["S1", "S2", "S3", "S4", "S5"]:

        csv_path = os.path.join(
            data_dir, f"scenario_{scenario}.csv"
        )

        # 피부 패턴 분석 함수 실행
        result = analyze_pattern(csv_path)

        print(f"\n===== {scenario} =====")

        # JSON 형식으로 보기 좋게 출력
        print(json.dumps(
            result,
            ensure_ascii=False,
            indent=4
        ))

    print("\n7일 피부 패턴 분석 함수 실행 완료!")