# 와인 리뷰 데이터 텍스트 분석 시스템

한국어 와인 리뷰 데이터를 수집, 통합, 분석하는 종합 텍스트 마이닝 시스템입니다. Google Sheets에서 데이터를 가져와 다양한 텍스트 분석 기법을 적용하여 인사이트를 도출합니다.

## 📋 목차

- [주요 기능](#주요-기능)
- [시스템 구조](#시스템-구조)
- [설치 및 실행](#설치-및-실행)
- [프로그램별 설명](#프로그램별-설명)
- [분석 기능](#분석-기능)
- [데이터 형식](#데이터-형식)
- [사용 방법](#사용-방법)

## 🎯 주요 기능

### 데이터 수집 및 통합
- **Google Sheets 연동**: 공개 Google Sheets에서 데이터 자동 수집
- **다중 소스 통합**: DailyShot과 NaverBlog 데이터를 하나로 통합

### 텍스트 분석
- **단순 빈도 분석**: 단어 출현 빈도 분석
- **TF-IDF 분석**: 중요 키워드 추출
- **감성 분석**: 긍정/부정/중립 분류
- **단어 네트워크 분석**: 단어 간 관계 시각화
- **CONCOR 분석**: 공출현(co-occurrence) 분석 및 클러스터링

### 시각화
- **인터랙티브 차트**: Plotly 기반 동적 그래프
- **네트워크 그래프**: Matplotlib + NetworkX 기반 네트워크 시각화
- **히트맵**: 공출현 행렬 시각화
- **다운로드 기능**: 분석 결과 테이블 및 그래프 PNG/CSV 다운로드

## 🏗 시스템 구조

```
와인 데이터 분석 시스템
│
├── 데이터 통합
│   └── dataCombined.py           # DailyShot + NaverBlog 데이터 통합
│
├── 분석 프로그램
│   ├── appCombined.py            # 통합 데이터 분석 (메인)
│   ├── appDaily.py               # DailyShot 데이터 분석
│   └── appNaver.py               # NaverBlog 데이터 분석
│
├── 공통 모듈
│   ├── common_stopwords.py       # 공통 불용어 관리
│   └── web_fonts.py              # 한글 폰트 지원
│
└── 데이터 파일
    └── combined_reviews.csv      # 통합 리뷰 데이터 (appCombined.py 대체 소스)
```

## 🚀 설치 및 실행

### 1. 필수 패키지 설치

```bash
pip install -r requirements.txt
```

### 2. 프로그램 실행

#### 데이터 통합 (DailyShot + NaverBlog) - 선택사항
```bash
python dataCombined.py
# 또는 커스텀 시트 ID 사용
python dataCombined.py --dailyshot_sheet_id YOUR_ID --naverblog_sheet_id YOUR_ID --output output.csv
```

> **참고**: `dataCombined.py`는 `combined_reviews.csv` 파일을 생성합니다. 이 파일은 `appCombined.py`에서 Google Sheets 로드 실패 시 대체 데이터 소스로 사용됩니다.

#### 분석 프로그램 실행

**통합 분석 (권장)**
```bash
streamlit run appCombined.py
```

**DailyShot 데이터 분석**
```bash
streamlit run appDaily.py
```

**NaverBlog 데이터 분석**
```bash
streamlit run appNaver.py
```

## 📖 프로그램별 설명

### 1. dataCombined.py - 데이터 통합 스크립트

DailyShot과 NaverBlog 데이터를 하나의 CSV 파일로 통합하는 명령줄 스크립트입니다.

**주요 기능:**
- Google Sheets에서 두 소스 데이터 자동 로드
- 컬럼명 자동 탐지 (대소문자 무시)
- 날짜 형식 자동 감지 및 통일
- 소스 구분 컬럼 추가

**출력 형식:**
- 컬럼: `데이터소스구분`, `작성일`, `글내용`
- 파일: `combined_reviews.csv` (기본값)

> **참고**: 생성된 CSV 파일은 `appCombined.py`에서 Google Sheets 로드 실패 시 자동으로 사용됩니다.

### 2. appCombined.py - 통합 분석 프로그램 (메인)

DailyShot과 NaverBlog 데이터를 통합하여 분석하는 메인 분석 프로그램입니다.

**데이터 소스:**
- Google Sheets (Sheet ID: `1eJleBF4ZczbCXCNb9zkCvbPO2ApKxSCGYJKmuvrLLBU`)
- 로컬 `combined_reviews.csv` (Google Sheets 로드 실패 시 대체 소스)

**필터 기능:**
- 소스 필터 (전체/Dailyshot/NaverBlog)
- 년도 필터 (다중 선택)

**분석 탭:**
1. **원본 데이터**: 필터링된 원본 데이터 표시
2. **단순 빈도 분석**: 단어 출현 빈도 분석 및 시각화
3. **TF-IDF 분석**: 중요 키워드 추출 및 시각화
4. **감성 분석**: 긍정/부정/중립 분류
5. **단어 네트워크**: 단어 간 관계 네트워크 시각화
6. **Concor 분석**: 공출현 분석 및 클러스터링

### 3. appDaily.py - DailyShot 데이터 분석

DailyShot 데이터만을 대상으로 분석하는 프로그램입니다.

**추가 기능:**
- 와인 종류별 필터
- 가격 카테고리 필터 (High/Medium/Low)
- 년도 필터
- 국가별 필터

**분석 탭:**
- 원본 데이터
- 단순 빈도 분석
- TF-IDF 분석
- 감성 분석
- 단어 네트워크

### 4. appNaver.py - NaverBlog 데이터 분석

NaverBlog 데이터만을 대상으로 분석하는 프로그램입니다.

**분석 탭:**
- 원본 데이터
- 단순 빈도 분석
- TF-IDF 분석
- 감성 분석
- 단어 네트워크

## 🔍 분석 기능 상세

### 1. 단순 빈도 분석

텍스트에서 단어의 출현 빈도를 계산하여 상위 N개 단어를 표시합니다.

**기능:**
- 상위 N개 단어 선택 (슬라이더)
- 빈도수 테이블 표시
- 막대 그래프 시각화 (Plotly)
- CSV/PNG 다운로드

### 2. TF-IDF 분석

Term Frequency-Inverse Document Frequency를 계산하여 문서 집합에서 중요한 키워드를 추출합니다.

**기능:**
- TF-IDF 점수 계산
- 상위 키워드 테이블
- TF-IDF 막대 그래프
- CSV/PNG 다운로드

### 3. 감성 분석

사전 기반 감성 점수를 계산하여 긍정/부정/중립으로 분류합니다.

**기능:**
- 감성 점수 계산
- 긍정/부정/중립 분류
- 감성 분포 통계
- 감성별 리뷰 목록

### 4. 단어 네트워크 분석

단어 간 공출현 관계를 네트워크 그래프로 시각화합니다.

**기능:**
- 키워드 추출 (TF-IDF + 빈도)
- 네트워크 그래프 생성 (Matplotlib + NetworkX)
- 중심성 분석 (연결 중심성, 매개 중심성, 근접 중심성, PageRank)
- 노드 크기/색상 조정
- PNG 다운로드

**시각화 특징:**
- 노드 크기: 중심성 점수에 비례
- 노드 색상: TF-IDF 점수 (YlOrRd 컬러맵)
- 한글 폰트 지원

### 5. CONCOR 분석 (공출현 분석)

같은 문서에서 함께 나타나는 단어 쌍을 분석하고 클러스터링합니다.

**기능:**
- 공출현 행렬 계산
- 상위 공출현 쌍 테이블
- 히트맵 시각화 (Plotly)
- 네트워크 그래프 (클러스터 포함)
- 커뮤니티 감지 (Greedy Modularity)
- 클러스터 시각화 (사각형)
- CSV/PNG 다운로드

**시각화 특징:**
- 노드: 직사각형 박스 (흰색 배경, 검은색 테두리)
- 엣지: 검은색 선 (공출현 횟수에 비례한 두께)
- 클러스터: 검은색 사각형 (커뮤니티 그룹)
- 한글 폰트 지원

## 📊 데이터 형식

### 입력 데이터 형식

**Google Sheets / CSV 형식:**
```
데이터소스구분 | 작성일 | 글내용
Dailyshot    | 2024-01-01 | 와인 리뷰 텍스트...
NaverBlog    | 2024-01-02 | 와인 리뷰 텍스트...
```

**필수 컬럼:**
- `데이터소스구분` (또는 `소스`): "Dailyshot" 또는 "NaverBlog"
- `작성일` (또는 `날짜`, `date`): 날짜 정보
- `글내용` (또는 `내용`, `리뷰`, `review`): 분석할 텍스트

**appDaily.py 추가 컬럼:**
- `와인종류`: 와인 종류 정보
- `가격`: 가격 정보 (High/Medium/Low로 자동 분류)
- `제조국`: 와인 제조국 정보

### 출력 데이터 형식

**분석 결과:**
- CSV 파일: UTF-8 BOM 인코딩 (Excel 호환)
- PNG 이미지: 300 DPI 고해상도

## 🎨 사용 방법

### 1. 데이터 준비

**방법 A: Google Sheets 사용 (권장)**
1. Google Sheets에 데이터 업로드
2. 시트를 공개 설정 (링크가 있는 모든 사용자에게 공개)
3. 프로그램에서 Sheet ID 설정

**방법 B: 로컬 CSV 사용 (appCombined.py만 해당)**
1. `dataCombined.py`로 데이터 통합
2. `combined_reviews.csv` 파일 생성
3. `appCombined.py`가 Google Sheets 로드 실패 시 자동으로 로컬 파일 사용

> **참고**: `appDaily.py`와 `appNaver.py`는 Google Sheets만 사용하며, CSV 대체 기능이 없습니다.

### 2. 분석 실행

1. Streamlit 프로그램 실행
2. 사이드바에서 필터 설정
   - 소스 선택
   - 년도 선택
   - (appDaily.py만) 와인 종류, 가격, 국가 선택
3. 분석 탭 선택
4. 설정 조정 (상위 N개, 최소 단어 길이 등)
5. 결과 확인 및 다운로드

### 3. 불용어 관리

**공통 불용어 설정:**
- `common_stopwords.py`에서 전역 불용어 관리
- 모든 분석 프로그램에 자동 적용

**프로그램별 불용어:**
- 사이드바에서 프리셋 불용어 선택
- 직접 불용어 입력 (쉼표/줄바꿈 구분)
- "불용어 삭제" 버튼으로 초기화

**기본 불용어:**
- 상시 불용어: "있는", "NAVER", "Corp", "합니다", "있습니다" 등
- 조사: "은", "는", "이", "가", "를", "을", "의"
- 단일 문자 단어 자동 제거

### 4. 결과 다운로드

**테이블 다운로드:**
- CSV 형식
- UTF-8 BOM 인코딩
- Excel에서 바로 열기 가능

**그래프 다운로드:**
- PNG 형식
- 300 DPI 고해상도
- 논문/보고서용으로 적합

## 🔧 기술 스택

### 핵심 라이브러리
- **Streamlit**: 웹 애플리케이션 프레임워크
- **Pandas**: 데이터 처리 및 분석
- **NumPy**: 수치 계산
- **NetworkX**: 네트워크 분석
- **Matplotlib**: 정적 그래프 시각화
- **Plotly**: 인터랙티브 그래프 시각화
- **scikit-learn**: TF-IDF 계산
- **kiwipiepy**: 한국어 형태소 분석

### 데이터 소스
- **Google Sheets**: 원격 데이터 소스 (공개 시트)
- **CSV 파일**: 로컬 데이터 파일 (대체 소스)

## 📝 주요 특징

### 텍스트 전처리
- 특수문자 제거
- 숫자만으로 된 토큰 제거
- 조사 제거 (을/를, 은/는, 이/가, 의)
- 단일 문자 단어 제거
- 불용어 필터링 (대소문자 무관)

### 한글 폰트 지원
- Windows: 시스템 폰트 (맑은 고딕, Malgun Gothic)
- Linux: Noto Sans KR (자동 다운로드)
- 그래프에서 한글 완벽 표시

### 성능 최적화
- 대용량 데이터 샘플링 옵션
- TF-IDF 벡터화 최적화
- 네트워크 중심성 선택적 계산

## 🐛 문제 해결

### Google Sheets 접근 오류
- **401/403 오류**: 시트 공개 설정 확인
- 해결: 시트 공유 → "링크가 있는 모든 사용자에게 공개"

### 한글 폰트 문제
- **글자가 깨짐**: `web_fonts.py` 확인
- 해결: Noto Sans KR 폰트 자동 다운로드 확인

### 데이터 로드 실패
- **빈 데이터**: Sheet ID 확인
- 해결: 로컬 `combined_reviews.csv` 파일 생성

### 메모리 부족
- **대용량 데이터**: 샘플링 옵션 사용
- 해결: TF-IDF/네트워크 분석에서 샘플링 체크박스 활성화

## 📄 라이선스

이 프로젝트는 교육 및 연구 목적으로 개발되었습니다.

---

**마지막 업데이트**: 2024년
