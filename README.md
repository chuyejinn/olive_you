# olive_you
7일간의 개인 라이프로그 및 환경 데이터 기반 AI 맞춤형 뷰티 헬스케어 서비스
## 피부 분석 및 맞춤형 루틴 모듈

### 구현 기능

- skinID 기반 피부 이미지 분석
- Open-Meteo API 기반 날씨 및 대기질 조회
- OpenAI Tool Calling 기반 지역 좌표 추출
- 피부 상태, 날씨, 개인 패턴 기반 맞춤형 루틴 생성

### 실행 환경

- Python 3.11.9
- requests
- openai
- python-dotenv

### 라이브러리 설치

`pip install -r requirements.txt`

### API 키 설정

`.env.example`을 참고하여 `.env` 파일 생성 후 OPENAI_API_KEY 입력

### skinID 서버 실행

별도의 skinID 프로젝트 설치 필요

- MediaPipe 버전: 0.10.21
- 실행 명령어: `python -m uvicorn src.app.main:app --reload --port 8000`
- API 주소: http://127.0.0.1:8000/scan

### 주요 함수

| 함수 | 역할 |
|---|---|
| analyze_skin(image_path) | 피부 이미지 분석 |
| get_weather(location_text) | 날씨 및 대기질 조회 |
| decide_routine(skin, weather, pattern) | 맞춤형 루틴 생성 |

### 테스트

- 날씨 조건 테스트: `python skin/test_routine.py`
- 목업 연동 테스트: `python test_integration.py`

### 테스트 결과

- 날씨 조건별 자동 테스트 10/10 통과
- 목업 데이터 연동 테스트 2/2 통과

### 참고 사항

- 피부 분석 점수는 의학적 진단값이 아닌 이미지 기반 추정값
- 실제 피부 분석 시 skinID 서버 실행 필수
- 목업 데이터를 활용한 테스트는 API 키 및 서버 없이 실행 가능