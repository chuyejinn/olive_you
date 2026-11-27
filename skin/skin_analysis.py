
import requests
import json


def analyze_skin(image_path):

    # skinID 피부 분석 API 주소
    url = "http://127.0.0.1:8000/scan"

    # 사진 파일을 읽고 skinID 서버에 전달
    with open(image_path, "rb") as image:
        response = requests.post(
            url,
            files={"image": image},
            timeout=60
        )

    # API 요청에 실패하면 오류 발생
    response.raise_for_status()

    # JSON 응답을 파이썬 딕셔너리로 변환
    result = response.json()

    # 피부 지표 7개 추출
    scores = result["scores"]

    # 팀 공통 형식에 맞게 얼굴 부위 설정
    # 부위별 세부 점수가 없으므로 빈 딕셔너리 사용
    regions = {
        "forehead": {},
        "nose": {},
        "cheeks": {},
        "chin": {}
    }

    # 피부 증상을 저장할 빈 리스트 생성
    symptoms = []

    # 각 피부 지표의 점수에 따라 증상 추가
    if scores["redness"] >= 0.6:
        symptoms.append("붉은기")

    if scores["oiliness"] >= 0.6:
        symptoms.append("유분 많음")

    if scores["texture"] >= 0.6:
        symptoms.append("거친 피부결")

    if scores["pores"] >= 0.6:
        symptoms.append("모공 두드러짐")

    if scores["blemishes"] >= 0.6:
        symptoms.append("잡티·트러블")

    # 수분은 다른 지표와 반대로 낮을 때 증상 추가
    if scores["hydration"] <= 0.4:
        symptoms.append("건조함")

    if scores["pigment"] >= 0.6:
        symptoms.append("색소침착")

    # 팀 공통 JSON 형식으로 결과 반환
    return {
        "scores": scores,
        "regions": regions,
        "symptoms": symptoms
    }


# 직접 실행할 경우에만 테스트 진행
if __name__ == "__main__":

    # 테스트용 사진 경로 설정
    image_path = "data/woman.jpg"

    # 피부 분석 함수 호출
    skin = analyze_skin(image_path)

    # 분석 결과 출력
    print(json.dumps(skin, indent=4, ensure_ascii=False))
