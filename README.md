# 올리브 YOU

시나리오 CSV의 7일 피부 기록과 오늘 얼굴 사진·날씨를 바탕으로 아침·낮·저녁 루틴과 추천·주의 성분을 보여주는 Gradio 앱입니다. 팀 함수가 패턴·피부·날씨·루틴·성분을 결정하고, OpenAI는 리포트의 설명을 작성합니다. 성분별 이유, KBeauty Verified™ 출처 및 올리브영 검색 링크는 팀 함수가 반환한 값을 표시합니다.

## 실행 환경

Windows와 Python 3.11을 기준으로 합니다. `olive_you`와 [skinID](https://github.com/kendimce/skinID)는 별도 폴더에 둡니다. 각 폴더에서 PowerShell 터미널을 여세요.

### 1. skinID 서버

`skinID` 폴더에서 처음 한 번 설치합니다.

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r .\requirements.txt 'mediapipe==0.10.21'
if (-not (Test-Path .\.env)) { Copy-Item .\.env.example .\.env }
```

같은 터미널에서 서버를 실행합니다. [상태 확인](http://127.0.0.1:8000/health)이 응답하면 터미널을 켜 둡니다.

```powershell
& .\.venv\Scripts\python.exe -m uvicorn src.app.main:app --host 127.0.0.1 --port 8000
```

### 2. 올리브 YOU 설치 및 설정

팀 저장소의 최상위 폴더에서 실행합니다.

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
if (-not (Test-Path .\.env)) { Copy-Item .\.env.example .\.env }
```

`.env`의 `OPENAI_API_KEY`는 날씨 위치 처리, 성분 임베딩, 리포트 생성에 사용합니다. `DATA_GO_KR_KEY`는 식약처 원료 성분 데이터를 가져올 때 사용합니다. 키는 각자 로컬 `.env`에 저장하세요.

### 3. 성분 데이터 준비

처음 설치한 PC에서 저장소 최상위 폴더를 기준으로 아래 세 줄을 순서대로 실행합니다. 이미 제품 데이터와 성분 문서가 검색되는 Chroma DB가 있으면 이 과정을 건너뜁니다. `ingredient.rag`를 다시 실행하면 기존 DB를 교체합니다.

```powershell
& .\.venv\Scripts\python.exe -m ingredient.build_products
& .\.venv\Scripts\python.exe -m ingredient.build_kb
& .\.venv\Scripts\python.exe -m ingredient.rag
```

생성된 `data/products.json`, `data/ingredients.json`, `data/chroma_ingredients/`와 `.env`는 로컬에서 관리합니다. 저장소의 `.gitignore`에 제외 규칙이 있습니다.

### 4. Gradio 실행 및 시연

```powershell
& .\.venv\Scripts\python.exe .\app.py
```

터미널의 로컬 주소를 브라우저에서 엽니다. **시나리오 선택 또는 7일 CSV 업로드 → 오늘 얼굴 사진 한 장 → 지역 입력 → 오늘 리포트 받기** 순서로 진행합니다. 팀 UI의 하단 메뉴에서 **홈 · 리포트 · 7일 기록 · 내 화장대**를 오갈 수 있어요. 리포트와 각 화면의 카드가 같은 분석 결과를 사용합니다.

**S6 · 사진 기록**은 `photo_demo_S6.csv`의 7일 피부 지표를 분석하고 `daily_skin_log.csv`의 날짜별 사진 기록을 **7일 기록** 메뉴에서 표시합니다. 정면·근접 사진 원본은 CSV에 적힌 `images/photo_demo/` 경로에 있을 때 갤러리에 표시됩니다. 파일이 빠진 날과 7일차처럼 촬영 기록이 없는 날은 각각 표시합니다. 리포트를 만들 때는 오늘 분석할 사진을 따로 올려 주세요.

- [S1 제품 트러블형 저장 리포트](demos/S1.md)와 [7일 그래프](data/graph_S1.png)
- [S2 건조 민감형 저장 리포트](demos/S2.md)와 [7일 그래프](data/graph_S2.png)

저장된 리포트는 가상 시나리오의 CSV와 예시 입력으로 만든 시연 자료입니다. 실제 결과에서 목업으로 대체된 단계는 처리 상태와 리포트 상단에 표시됩니다.

## 검증 결과

| 항목 | 결과 | 확인 범위 |
| --- | --- | --- |
| 7일 패턴 분석 | 5/5 | S1~S5의 제품·날씨 후보, JSON 키, 근거 확인 |
| 루틴 규칙 | 10/10 | 환경 조합과 경계값에서 미스트·선크림 덧바르기·이중세안 결정 확인 |
| 패턴과 루틴 연결 | 2/2 | S2 분석을 사용해 예상 루틴 일치와 개인 패턴 반영 확인 |
| 성분 추천 | 공통 계약 통과 | 기존 사진·목업 패턴으로 반환 키, 추천 근거·출처 링크 확인 |
| 기존 브라우저 통합 시연 | 30초 이내 | 사용자 PC의 S1 측정. 사진 업로드부터 리포트까지이며 정확한 초 값은 기록하지 않음 |
| skinID 중지 시 대체 | 리포트·그래프 표시 | 사용자 PC 기존 버전에서 확인. 통합본에서는 목업 표기도 오프라인으로 확인 |
| 대표 PC 최종 시연 | 확인 필요 | 이 버전 적용 후 S1 실행과 30초 기준 재확인 |

프로젝트 폴더에서 아래 명령으로 팀 테스트를 실행할 수 있습니다. 성분 테스트는 `.env`와 로컬 성분 DB가 준비된 경우 실행하세요.

```powershell
& .\.venv\Scripts\python.exe .\pattern\test_pattern.py
& .\.venv\Scripts\python.exe .\skin\test_routine.py
& .\.venv\Scripts\python.exe .\test_integration.py
& .\.venv\Scripts\python.exe -m ingredient.test_recommend
```

피부 지표는 이미지에서 추정한 값이며, 의심 제품은 7일 기록에서 관찰된 원인 후보입니다.
