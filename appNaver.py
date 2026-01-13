# -*- coding: utf-8 -*-
import streamlit as st
import pandas as pd
import numpy as np
import re
import os
import networkx as nx
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import requests
from io import StringIO, BytesIO
import platform
from collections import defaultdict
import tempfile
import shutil

# 웹폰트 주입 (Streamlit UI용)
try:
    from web_fonts import inject_noto_sans_kr
except ImportError:
    def inject_noto_sans_kr():
        """web_fonts.py가 없을 경우 fallback"""
        pass

from sklearn.feature_extraction.text import TfidfVectorizer

# Matplotlib for network visualization (Windows 환경용 - 한글 폰트 지원)

# Plotly for interactive charts (HTML rendering - 한글 100% 보장, 리눅스 환경 완벽 지원)
import plotly.graph_objects as go
import plotly.express as px

# ---------------------------
# 한글 폰트 설정 (근본적 해결)
# ---------------------------
# 전역 폰트 속성 객체 (모든 그래프에서 사용)
KOREAN_FONT_PROP = None

def download_font_if_needed(font_url, font_filename):
    """폰트 파일을 다운로드하여 임시 경로에 저장 (web_fonts.py 방식 참고)"""
    try:
        # 임시 디렉토리 생성
        temp_dir = tempfile.gettempdir()
        font_path = os.path.join(temp_dir, font_filename)
        
        # 이미 다운로드된 경우 재사용
        if os.path.exists(font_path) and os.path.getsize(font_path) > 10000:  # 최소 10KB
            return font_path
        
        # 폰트 다운로드
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(font_url, timeout=30, stream=True, headers=headers)
        response.raise_for_status()
        
        with open(font_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        
        # 파일 크기 확인 (최소 10KB - 폰트 파일은 보통 수백 KB)
        if os.path.getsize(font_path) < 10240:
            os.remove(font_path)
            return None
        
        return font_path
    except Exception:
        return None

def setup_korean_font():
    """Streamlit Cloud(리눅스)와 로컬 환경 모두 지원하는 한글 폰트 설정"""
    global KOREAN_FONT_PROP
    
    # 시도할 폰트 경로 목록 (우선순위 순)
    font_paths = [
        # 레포지토리 내부 폰트 (가장 우선)
        "assets/fonts/NotoSansKR-Regular.ttf",
        "assets/fonts/NanumGothic.ttf",
        # Streamlit Cloud 기본 경로
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
        "/usr/share/fonts/truetype/nanum/NanumBarunGothic.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",  # 한글 미지원이지만 fallback
    ]
    
    # 로컬 환경 경로 추가
    system = platform.system()
    if system == 'Windows':
        font_paths.extend([
            "C:/Windows/Fonts/malgun.ttf",
            "C:/Windows/Fonts/gulim.ttc",
        ])
    elif system == 'Darwin':
        font_paths.extend([
            "/System/Library/Fonts/AppleGothic.ttf",
            "/Library/Fonts/AppleGothic.ttf",
        ])
    
    # 현재 작업 디렉토리 기준으로도 검색
    current_dir_fonts = [
        "./assets/fonts/NotoSansKR-Regular.ttf",
        "./assets/fonts/NanumGothic.ttf",
        "./fonts/NotoSansKR-Regular.ttf",
        "./fonts/NanumGothic.ttf",
    ]
    font_paths = current_dir_fonts + font_paths
    
    # 폰트 파일 찾기 및 등록
    font_found = False
    for font_path in font_paths:
        try:
            if os.path.exists(font_path):
                # FontProperties 객체 생성 및 matplotlib에 등록
                KOREAN_FONT_PROP = fm.FontProperties(fname=font_path)
                font_name = KOREAN_FONT_PROP.get_name()
                
                # matplotlib 전역 설정
                plt.rcParams['font.family'] = font_name
                plt.rcParams['font.sans-serif'] = [font_name, 'DejaVu Sans', 'Arial Unicode MS']
                
                # 폰트 매니저에 명시적으로 추가 (중요!)
                fm.fontManager.addfont(font_path)
                fm._rebuild()  # Streamlit Cloud font cache rebuild
                
                font_found = True
                break
        except Exception:
            continue
    
    # 폰트를 찾지 못한 경우 다운로드 시도 (Streamlit Cloud 등에서)
    # web_fonts.py와 동일하게 Noto Sans KR을 우선 사용
    if not font_found:
        try:
            # Noto Sans KR TTF 다운로드 (Google Fonts - TTF 버전)
            # web_fonts.py는 웹폰트를 사용하지만, matplotlib에는 TTF 파일이 필요
            font_url = "https://github.com/google/fonts/raw/main/ofl/notosanskr/NotoSansKR-Regular.ttf"
            downloaded_path = download_font_if_needed(font_url, "NotoSansKR-Regular.ttf")
            
            if downloaded_path and os.path.exists(downloaded_path):
                KOREAN_FONT_PROP = fm.FontProperties(fname=downloaded_path)
                font_name = KOREAN_FONT_PROP.get_name()
                plt.rcParams['font.family'] = font_name
                plt.rcParams['font.sans-serif'] = [font_name, 'Noto Sans KR', 'DejaVu Sans', 'Arial Unicode MS']
                fm.fontManager.addfont(downloaded_path)
                fm._rebuild()  # Streamlit Cloud font cache rebuild
                font_found = True
        except Exception:
            pass
    
    # 다운로드 실패 시 NanumGothic 다운로드 시도
    if not font_found:
        try:
            # NanumGothic 다운로드 (NAVER 공식 GitHub)
            font_url = "https://github.com/naver/nanumfont/releases/download/VER2.5/NanumGothic.ttf"
            downloaded_path = download_font_if_needed(font_url, "NanumGothic.ttf")
            
            if downloaded_path and os.path.exists(downloaded_path):
                KOREAN_FONT_PROP = fm.FontProperties(fname=downloaded_path)
                font_name = KOREAN_FONT_PROP.get_name()
                plt.rcParams['font.family'] = font_name
                plt.rcParams['font.sans-serif'] = [font_name, 'NanumGothic', 'DejaVu Sans', 'Arial Unicode MS']
                fm.fontManager.addfont(downloaded_path)
                fm._rebuild()  # Streamlit Cloud font cache rebuild
                font_found = True
        except Exception:
            pass
    
    # 폰트를 찾지 못한 경우 이름으로 시도
    if not font_found:
        try:
            system = platform.system()
            if system == 'Windows':
                plt.rcParams['font.family'] = 'Malgun Gothic'
            elif system == 'Darwin':
                plt.rcParams['font.family'] = 'AppleGothic'
            else:
                plt.rcParams['font.family'] = 'NanumGothic'
            
            plt.rcParams['font.sans-serif'] = ['NanumGothic', 'Malgun Gothic', 'AppleGothic', 'DejaVu Sans']
            # 이름 기반 FontProperties 생성
            KOREAN_FONT_PROP = fm.FontProperties(family=plt.rcParams['font.family'])
        except Exception:
            # 최후의 수단: 기본 폰트
            plt.rcParams['font.family'] = 'sans-serif'
            plt.rcParams['font.sans-serif'] = ['NanumGothic', 'DejaVu Sans', 'Arial Unicode MS']
            KOREAN_FONT_PROP = fm.FontProperties(family='sans-serif')
    
    plt.rcParams['axes.unicode_minus'] = False  # 마이너스 기호 깨짐 방지

setup_korean_font()

# ---------------------------
# 불용어(사용자 정의) 유틸
# ---------------------------
# 공통 불용어 설정 파일 import
try:
    from common_stopwords import get_always_stopwords, get_preset_stopwords, add_stopword, remove_stopword, clear_all_stopwords
except ImportError:
    # common_stopwords.py가 없을 경우 fallback
    def get_always_stopwords():
        return {
            "있는", "NAVER", "Corp", "OpenStreetMap지도", "있습니다", "합니다",
            "그리고", "있어요", "데이타x", "하고", "범례부동산거리읍", "입니다",
            "com", "같은", "50m", "동시", "더보기", "amp",
            "은", "는", "이", "가", "를", "을", "의",
        }
    def get_preset_stopwords():
        return ["진짜", "정말", "너무", "완전", "그냥", "약간", "조금", "매우", "그리고", "근데", "그래서", "또", "엄청", "되게"]
    def add_stopword(word): pass
    def remove_stopword(word): pass
    def clear_all_stopwords(): pass

def parse_stopwords_input(text):
    """쉼표/줄바꿈으로 입력된 불용어를 set으로 파싱합니다."""
    if text is None:
        return set()
    s = str(text).strip()
    if not s:
        return set()
    # 쉼표/줄바꿈 기반 분리
    parts = re.split(r"[,\n\r]+", s)
    return {p.strip() for p in parts if p and p.strip()}

def remove_stopwords_from_clean_text(clean_text_str, stopwords_set):
    """이미 정제된 clean 텍스트에서 불용어를 제거합니다."""
    # 공통 불용어 설정 파일에서 상시 불용어 가져오기
    ALWAYS_STOPWORDS = get_always_stopwords()
    stopwords_set = set(stopwords_set or set()) | ALWAYS_STOPWORDS
    lower_stop = {w.lower() for w in stopwords_set}

    if not stopwords_set:
        # 불용어가 없어도 1글자 토큰은 제외 (len >= 2 확인)
        if clean_text_str is None or pd.isna(clean_text_str):
            return ""
        words = [w for w in str(clean_text_str).split() if w and len(w) >= 2 and w not in stopwords_set and w.lower() not in lower_stop]
        return " ".join(words).strip()
    if clean_text_str is None or pd.isna(clean_text_str):
        return ""
    s = str(clean_text_str).strip()
    if not s:
        return ""
    # 불용어 제거(대소문자 무관) + 1글자 토큰 제거 (len >= 2 확인)
    words = [w for w in s.split() if w and len(w) >= 2 and w not in stopwords_set and w.lower() not in lower_stop]
    return " ".join(words).strip()


# ---------------------------
# 1. 구글 시트에서 데이터 가져오기
# ---------------------------
# 구글 시트 ID (Naver Blog)
SHEET_ID = "1rAW3lgUrTasneyiH46FtOgYcp8pwr_UNm_hZ5SsRdGo"

@st.cache_data
def load_google_sheet(sheet_id):
    """구글 시트에서 데이터를 가져옵니다."""
    # 여러 URL 형식 시도
    urls = [
        f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv",
        f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv",
        f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid=0",
    ]
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    for url in urls:
        try:
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            # CSV 데이터 읽기
            csv_data = StringIO(response.text)
            df = pd.read_csv(csv_data, encoding='utf-8')
            
            if not df.empty:
                return df
        except Exception as e:
            continue
    
    st.error("구글 시트 데이터를 불러오는 중 오류가 발생했습니다. 시트가 공개되어 있는지 확인해주세요.")
    return pd.DataFrame()

def process_data(df_raw):
    """원본 데이터를 처리하여 분석 가능한 형태로 변환합니다."""
    if df_raw.empty:
        return None, None
    
    # 리뷰텍스트 컬럼 찾기 (Naver Blog 전용 - "글내용" 우선)
    review_column = None
    for col in df_raw.columns:
        col_str = str(col)
        if "글내용" in col_str:
            review_column = col
            break
        elif not review_column and ("내용" in col_str or "텍스트" in col_str or "리뷰" in col_str or "review" in col_str.lower()):
            review_column = col
    
    if review_column is None:
        st.error(f"리뷰 텍스트 컬럼을 찾을 수 없습니다. 사용 가능한 컬럼: {list(df_raw.columns)}")
        return None, None
    
    # 리뷰텍스트가 있는 행만 필터링
    df = df_raw[df_raw[review_column].notna() & (df_raw[review_column].astype(str).str.strip().str.len() > 5)].copy()
    
    # 컬럼명 변경
    df = df.rename(columns={review_column: "review"})
    
    # 추가 정보 컬럼명 변경 (있는 경우, 중복 방지)
    # 이미 변경된 컬럼명을 추적
    renamed_cols = {"review"}
    rename_mapping = {}
    
    for col in df.columns:
        # 이미 변경된 컬럼은 건너뛰기
        if col in renamed_cols:
            continue
            
        # 이미 변경할 이름으로 존재하는 컬럼이 있으면 건너뛰기
        # Naver Blog에는 별점, 제조국, 와인명이 없으므로 제거
        if "작성일" in str(col) or "날짜" in str(col) or "date" in str(col).lower():
            if "date" not in renamed_cols:
                rename_mapping[col] = "date"
                renamed_cols.add("date")
        elif "제목" in str(col) or "title" in str(col).lower():
            if "title" not in renamed_cols:
                rename_mapping[col] = "title"
                renamed_cols.add("title")
        elif "글쓴이" in str(col) or "작성자" in str(col) or "author" in str(col).lower():
            if "author" not in renamed_cols:
                rename_mapping[col] = "author"
                renamed_cols.add("author")
    
    # 한 번에 모든 컬럼명 변경
    if rename_mapping:
        df = df.rename(columns=rename_mapping)
    
    # 년도 추출 (다양한 날짜 형식 지원)
    if "date" in df.columns:
        def extract_year(date_str):
            try:
                date_str = str(date_str).strip()
                # YYYYMMDD 형식 (예: 20251229)
                if len(date_str) == 8 and date_str.isdigit():
                    year = int(date_str[:4])
                    if 2000 <= year <= 2100:
                        return year
                # YYYY-MM-DD 형식
                if '-' in date_str:
                    year = date_str.split('-')[0]
                    if year.isdigit() and len(year) == 4:
                        return int(year)
                # YYYY/MM/DD 형식
                if '/' in date_str:
                    year = date_str.split('/')[0]
                    if year.isdigit() and len(year) == 4:
                        return int(year)
                # 다른 형식에서 4자리 연도 추출
                year_match = re.search(r'(\d{4})', date_str)
                if year_match:
                    year = int(year_match.group(1))
                    if 2000 <= year <= 2100:
                        return year
                return None
            except:
                return None
        
        df["year"] = df["date"].apply(extract_year)
    
    # 필요한 컬럼만 선택 (Naver Blog용)
    cols_to_keep = ["review"] + [col for col in ["year", "title", "author"] if col in df.columns]
    df = df[cols_to_keep].reset_index(drop=True)
    return df, df_raw

# ---------------------------
# 2. 전처리 함수
# ---------------------------
def remove_particles(word: str) -> str:
    """단어 끝에 붙은 조사를 제거하여 원형으로 변환"""
    # 조사 목록 (을/를, 은/는, 이/가, 의)
    particles = ["을", "를", "은", "는", "이", "가", "의"]
    
    # 오타 수정 (외인을 -> 와인)
    if word.startswith("외인"):
        word = "와인" + word[2:]
    
    # 조사 제거
    for particle in particles:
        if word.endswith(particle) and len(word) > len(particle):
            word = word[:-len(particle)]
            break  # 하나의 조사만 제거
    
    return word


def clean_text(text):
    """텍스트를 정제합니다."""
    # NaN, None, 숫자 등 문자열이 아닌 값 처리
    if pd.isna(text) or text is None:
        return ""
    
    # 문자열로 변환
    text = str(text)
    
    # 빈 문자열 처리
    if not text or len(text.strip()) == 0:
        return ""
    
    # 정규표현식으로 특수문자 제거 (한글, 영문, 숫자, 공백은 유지)
    # 한글 유니코드 범위: \uAC00-\uD7A3 (가-힣)
    # 한글 자모: \u1100-\u11FF, \u3130-\u318F
    text = re.sub(r"[^\w\s\uAC00-\uD7A3\u1100-\u11FF\u3130-\u318F]", " ", text)
    text = re.sub(r"\s+", " ", text)
    
    # 숫자만 있는 토큰 제거 및 조사 제거 (한글, 영문이 포함된 단어는 유지)
    # + 1글자 토큰 제거
    words = []
    for w in text.split():
        if w and len(w) >= 2 and not re.match(r'^\d+$', w):
            cleaned_word = remove_particles(w)
            # 조사 제거 후에도 1글자 이상인 경우만 추가
            if len(cleaned_word) >= 2:
                words.append(cleaned_word)
    return " ".join(words).strip()

# ---------------------------
# 분석 함수들 (년도별 필터링 지원)
# ---------------------------
def calculate_tfidf(df_filtered):
    """TF-IDF 계산 (메모리 최적화)"""
    # 데이터 크기에 따라 파라미터 조정
    n_docs = len(df_filtered)
    
    # 큰 데이터셋의 경우 더 보수적인 설정
    if n_docs > 5000:
        max_features = 10000
        # min_df를 비율로 사용 (더 안정적)
        min_df = max(1, int(n_docs * 0.0005))  # 최소 0.05% 문서에 나타나야 함 (최소 1)
        ngram_range = (1, 1)  # 단어만 사용 (2-gram 제외)
    elif n_docs > 2000:
        max_features = 20000
        min_df = max(1, int(n_docs * 0.0005))  # 최소 1
        ngram_range = (1, 1)
    elif n_docs > 1000:
        max_features = 30000
        min_df = 1  # 작은 샘플에서는 1로 고정
        ngram_range = (1, 1)
    else:
        max_features = 50000
        min_df = 1  # 매우 작은 샘플에서는 1로 고정
        ngram_range = (1, 2)
    
    # 빈 텍스트 필터링
    df_clean = df_filtered[df_filtered["clean"].str.len() > 0]
    if df_clean.empty:
        return pd.Series(dtype=float), None
    
    vectorizer = TfidfVectorizer(
        max_df=0.95,  # 상한도 완화
        min_df=min_df,
        max_features=max_features,  # 최대 특성 수 제한
        ngram_range=ngram_range,
        stop_words=None
    )
    
    try:
        tfidf = vectorizer.fit_transform(df_clean["clean"])
    except ValueError as e:
        # min_df가 너무 높아서 에러가 발생한 경우, min_df를 낮춰서 재시도
        if "no terms remain" in str(e).lower() or "after pruning" in str(e).lower():
            # 점진적으로 min_df 낮추기 (정수만 사용)
            for attempt_min_df in [2, 1]:
                try:
                    vectorizer = TfidfVectorizer(
                        max_df=0.95,
                        min_df=attempt_min_df,
                        max_features=max_features,
                        ngram_range=ngram_range,
                        stop_words=None
                    )
                    tfidf = vectorizer.fit_transform(df_clean["clean"])
                    break
                except ValueError:
                    continue
            else:
                # 마지막 시도: min_df=1 (정수)로 강제, max_features 제한 없음
                vectorizer = TfidfVectorizer(
                    max_df=0.95,
                    min_df=1,
                    max_features=None,  # 제한 없음
                    ngram_range=ngram_range,
                    stop_words=None
                )
                tfidf = vectorizer.fit_transform(df_clean["clean"])
        else:
            raise
    
    # Sparse matrix를 직접 사용하여 메모리 절약
    # 각 특성의 평균 TF-IDF 점수 계산 (sparse matrix에서 직접)
    feature_names = vectorizer.get_feature_names_out()
    
    # 숫자만 있는 특성 제거 (단어가 아닌 토큰 필터링)
    valid_indices = []
    valid_names = []
    for i, name in enumerate(feature_names):
        # 숫자만 있는 특성은 제외 (한글, 영문, 언더스코어가 포함된 경우만 유지)
        if not re.match(r'^\d+$', str(name)):
            valid_indices.append(i)
            valid_names.append(name)
    
    if len(valid_indices) == 0:
        return pd.Series(dtype=float), vectorizer
    
    # 유효한 특성만 사용
    tfidf_mean = pd.Series(
        np.array(tfidf.mean(axis=0)).flatten()[valid_indices],
        index=valid_names
    ).sort_values(ascending=False).head(20)
    
    return tfidf_mean, vectorizer

def extract_keywords_from_reviews(df_filtered, min_word_length=2, top_n=100):
    """리뷰에서 중요한 키워드 추출 (TF-IDF + 빈도 분석 결합)"""
    tfidf_mean, _ = calculate_tfidf(df_filtered)
    tfidf_keywords = set(tfidf_mean.head(50).index.tolist() if not tfidf_mean.empty else [])
    
    # 빈도 분석
    all_words = [w for text in df_filtered["clean"] 
                 for w in text.split() if len(w) >= min_word_length and not re.match(r'^\d+$', w)]
    
    if not all_words:
        return [], {}
    
    word_freq = pd.Series(all_words).value_counts()
    freq_keywords = set(word_freq.head(50).index.tolist())
    
    # 키워드 결합 및 점수 계산
    all_keywords = tfidf_keywords.union(freq_keywords)
    if not all_keywords:
        return [], {}
    
    keyword_scores = {
        kw: {
            'tfidf': float(tfidf_mean.get(kw, 0)),
            'freq': float(word_freq.get(kw, 0)),
            'combined': float(tfidf_mean.get(kw, 0)) * 0.6 + float(word_freq.get(kw, 0)) * 0.4
        }
        for kw in all_keywords
    }
    
    # 상위 N개 키워드 선택
    selected_keywords = sorted(all_keywords, key=lambda x: keyword_scores[x]['combined'], reverse=True)[:top_n]
    return selected_keywords, keyword_scores

def build_word_network(df_filtered, min_word_length=2, top_n=100, window_size=5, compute_all_centrality=False):
    """개선된 단어 네트워크 구축 - 모든 중요한 키워드 사용 (성능 최적화)"""
    # 중요한 키워드 추출
    keywords, keyword_scores = extract_keywords_from_reviews(df_filtered, min_word_length, top_n)
    
    # 키워드를 set으로 변환하여 빠른 조회
    keywords_set = set(keywords)
    
    # 키워드만 포함하는 토큰 리스트 생성
    keyword_tokens = []
    for text in df_filtered["clean"]:
        words = text.split()
        # 키워드만 필터링 (set 조회로 최적화)
        filtered_words = [w for w in words if w in keywords_set and len(w) >= min_word_length]
        if len(filtered_words) > 0:
            keyword_tokens.append(filtered_words)
    
    # 네트워크 구축 (윈도우 기반 - 같은 문장/윈도우 내 단어들 연결)
    # 성능 최적화: defaultdict와 edge weight 딕셔너리 사용
    edge_weights = defaultdict(int)
    word_freq_in_network = defaultdict(int)
    
    for doc in keyword_tokens:
        # 각 문서에서 단어 빈도 계산
        for word in doc:
            word_freq_in_network[word] += 1
        
        # 윈도우 기반 연결 (같은 문서 내 단어들을 윈도우 크기만큼 연결)
        # 최적화: 중복 체크 없이 딕셔너리에 직접 추가
        for i in range(len(doc)):
            for j in range(i+1, min(i+window_size+1, len(doc))):
                if doc[i] != doc[j]:
                    # 정렬하여 무방향 그래프로 처리
                    edge = tuple(sorted([doc[i], doc[j]]))
                    edge_weights[edge] += 1
    
    # 그래프 생성 (한 번에 엣지 추가)
    G = nx.Graph()
    for (u, v), weight in edge_weights.items():
        G.add_edge(u, v, weight=weight)
    
    if not G.nodes():
        empty_df = pd.DataFrame(columns=['word', 'degree_centrality', 'betweenness_centrality', 
                                        'closeness_centrality', 'pagerank', 'frequency', 'tfidf_score'])
        return G, empty_df, {}, keyword_scores, word_freq_in_network
    
    # 노드 속성 추가
    for node in G.nodes():
        G.nodes[node]['frequency'] = word_freq_in_network.get(node, 0)
        G.nodes[node]['tfidf_score'] = keyword_scores.get(node, {}).get('tfidf', 0)
        G.nodes[node]['combined_score'] = keyword_scores.get(node, {}).get('combined', 0)
    
    # 중심성 계산 (성능 최적화: 항상 계산하는 것은 degree와 pagerank만)
    try:
        degree_centrality = nx.degree_centrality(G)
        pagerank = nx.pagerank(G, max_iter=50)  # 반복 횟수 제한
    except Exception as e:
        # 중심성 계산 실패 시 빈 딕셔너리 반환
        degree_centrality = {node: 0.0 for node in G.nodes()}
        pagerank = {node: 0.0 for node in G.nodes()}
    
    # 느린 중심성은 선택적으로만 계산
    if compute_all_centrality and len(G.nodes()) < 200:  # 노드가 200개 미만일 때만
        try:
            betweenness_centrality = nx.betweenness_centrality(G)
            closeness_centrality = nx.closeness_centrality(G)
        except Exception:
            betweenness_centrality = {node: 0.0 for node in G.nodes()}
            closeness_centrality = {node: 0.0 for node in G.nodes()}
    else:
        # 큰 그래프의 경우 기본값 사용
        betweenness_centrality = {node: 0.0 for node in G.nodes()}
        closeness_centrality = {node: 0.0 for node in G.nodes()}
    
    # 중심성 데이터프레임 생성
    nodes_list = list(G.nodes())
    cent_df = pd.DataFrame({
        'word': nodes_list,
        'degree_centrality': [degree_centrality.get(n, 0) for n in nodes_list],
        'betweenness_centrality': [betweenness_centrality.get(n, 0) for n in nodes_list],
        'closeness_centrality': [closeness_centrality.get(n, 0) for n in nodes_list],
        'pagerank': [pagerank.get(n, 0) for n in nodes_list],
        'frequency': [word_freq_in_network.get(n, 0) for n in nodes_list],
        'tfidf_score': [keyword_scores.get(n, {}).get('tfidf', 0) for n in nodes_list]
    }).sort_values('degree_centrality', ascending=False)
    
    return G, cent_df, degree_centrality, keyword_scores, word_freq_in_network

def calculate_word_frequency(df_filtered, top_n=30):
    """단순 빈도 분석"""
    all_words = [w for text in df_filtered["clean"] 
                 for w in text.split() if w and not re.match(r'^\d+$', w)]
    
    if not all_words:
        return pd.Series(dtype=int)
    
    return pd.Series(all_words).value_counts().head(top_n)

def calculate_sentiment(df_filtered):
    """감성 점수 계산"""
    positive_words = ["맛있", "좋", "최고", "추천", "부드럽", "행복"]
    negative_words = ["별로", "싫", "비추", "인위적", "달고", "버림"]
    
    def sentiment_score(text):
        # NaN, None, 숫자 등 문자열이 아닌 값 처리
        if pd.isna(text) or text is None:
            return 0
        
        # 문자열로 변환
        text = str(text)
        
        # 빈 문자열 처리
        if not text or len(text.strip()) == 0:
            return 0
        
        score = 0
        for p in positive_words:
            if p in text:
                score += 1
        for n in negative_words:
            if n in text:
                score -= 1
        return score
    
    df_filtered = df_filtered.copy()
    df_filtered["sentiment_score"] = df_filtered["review"].apply(sentiment_score)
    df_filtered["sentiment"] = df_filtered["sentiment_score"].apply(
        lambda x: "긍정" if x > 0 else "부정" if x < 0 else "중립"
    )
    return df_filtered

# ---------------------------
# 6. Streamlit UI
# ---------------------------
# st.set_page_config()는 반드시 첫 번째 Streamlit 명령이어야 함
st.set_page_config(layout="wide")

# 웹폰트 주입 (Streamlit UI용 - web_fonts.py 활용)
# st.set_page_config() 이후에 호출해야 함
inject_noto_sans_kr()

st.markdown(
    "<h1 style='font-size:2.25rem; line-height:1.2; margin:0 0 0.25rem 0;'>📝 Naver Blog 텍스트 분석 대시보드</h1>",
    unsafe_allow_html=True,
)

# 데이터 로드 (Naver Blog 전용)
df_raw = load_google_sheet(SHEET_ID)

if df_raw.empty:
    st.error("데이터를 불러올 수 없습니다. 구글 시트가 공개되어 있는지 확인해주세요.")
    st.stop()

# 데이터 처리
df, df_raw_processed = process_data(df_raw)

if df is None:
    st.error("데이터 처리 중 오류가 발생했습니다.")
    st.stop()

# 데이터 정보 표시
st.sidebar.header("📊 데이터 정보")
st.sidebar.write("**데이터셋:** Naver Blog")
st.sidebar.metric("총 리뷰 수", len(df))
if "author" in df.columns:
    st.sidebar.write("**작성자별 분포 (상위 10개):**")
    st.sidebar.dataframe(df["author"].value_counts().head(10), use_container_width=True)

# 년도별 필터링
st.sidebar.header("🔍 년도 필터")
if "year" in df.columns:
    available_years = sorted([y for y in df["year"].dropna().unique() if y is not None])
    if available_years:
        selected_years = st.sidebar.multiselect(
            "분석할 년도를 선택하세요 (전체 선택 시 모든 년도 포함)",
            options=available_years,
            default=available_years
        )
        if selected_years:
            df_filtered = df[df["year"].isin(selected_years)].copy()
            st.sidebar.metric("선택된 리뷰 수", len(df_filtered))
        else:
            df_filtered = df.copy()
            st.sidebar.warning("년도를 선택해주세요. 전체 데이터로 분석합니다.")
    else:
        df_filtered = df.copy()
        st.sidebar.info("년도 정보가 없습니다. 전체 데이터로 분석합니다.")
else:
    df_filtered = df.copy()
    st.sidebar.info("작성일 정보가 없어 년도별 필터링을 사용할 수 없습니다.")

# ---------------------------
# 불용어 설정 (사이드바)
# ---------------------------
st.sidebar.header("🧹 불용어 설정")
preset_stopwords = get_preset_stopwords()

# "적용" 버튼을 눌렀을 때만 분석에 반영되도록 form + session_state 사용
if "applied_preset_stopwords" not in st.session_state:
    st.session_state.applied_preset_stopwords = []
if "applied_stopwords_input" not in st.session_state:
    st.session_state.applied_stopwords_input = ""

with st.sidebar.form("stopwords_form", clear_on_submit=False):
    selected_preset_stopwords = st.multiselect(
        "자주 쓰는 불용어 선택",
        options=preset_stopwords,
        default=st.session_state.applied_preset_stopwords,
        help="선택한 단어는 분석(빈도/TF-IDF/네트워크)에서 제외됩니다."
    )
    user_stopwords_input = st.text_area(
        "추가 불용어 직접 입력 (쉼표/줄바꿈으로 구분)",
        value=st.session_state.applied_stopwords_input,
        placeholder="예: 진짜, 정말, 너무",
        help="여기에 입력한 단어도 분석에서 제외됩니다."
    )
    submitted = st.form_submit_button("적용")
    # 불용어 삭제 버튼 추가
    clear_submitted = st.form_submit_button("🗑️ 불용어 삭제", use_container_width=True)

if clear_submitted:
    # 모든 불용어 삭제 (기본 조사만 유지)
    clear_all_stopwords()
    st.session_state.applied_preset_stopwords = []
    st.session_state.applied_stopwords_input = ""
    st.sidebar.success("✅ 모든 불용어가 삭제되었습니다. (기본 조사는 유지됩니다)")
    st.rerun()

if submitted:
    st.session_state.applied_preset_stopwords = selected_preset_stopwords
    st.session_state.applied_stopwords_input = user_stopwords_input
    st.sidebar.success("불용어가 적용되었습니다.")

user_stopwords_set = set(st.session_state.applied_preset_stopwords) | parse_stopwords_input(st.session_state.applied_stopwords_input)

# 전처리 다시 수행 (필터링된 데이터에 대해)
df_filtered["clean"] = df_filtered["review"].apply(clean_text)

# 사용자 불용어 적용 (clean 텍스트 기반 분석에 반영)
if user_stopwords_set:
    df_filtered["clean"] = df_filtered["clean"].apply(lambda x: remove_stopwords_from_clean_text(x, user_stopwords_set))

# 빈 텍스트 제거
df_filtered = df_filtered[df_filtered["clean"].str.len() > 0].reset_index(drop=True)

tab1, tab2, tab3, tab4, tab5 = st.tabs(["📋 원본 데이터", "📈 단순빈도분석", "📊 TF-IDF", "🧠 감성 분석", "🕸 단어 네트워크"])

# -------- 원본 데이터 --------
with tab1:
    st.subheader("구글 시트 원본 데이터")
    st.write("**데이터셋:** Naver Blog")
    
    # 분석 대상 컬럼 정보 표시
    if df_raw_processed is not None:
        review_cols = [col for col in df_raw_processed.columns 
                      if any(x in str(col) for x in ["글내용", "내용", "텍스트", "리뷰"]) or "review" in str(col).lower()]
        if review_cols:
            st.success(f"✅ **분석 대상 컬럼:** `{review_cols[0]}` (→ `review`로 변경됨)")
            st.caption(f"원본 데이터 컬럼 수: {len(df_raw_processed.columns)}개 | 유효한 리뷰 데이터: {len(df)}개 행")
    
    if "year" in df.columns and not df["year"].isna().all():
        st.info(f"전체 데이터: {len(df)}개 리뷰 | 년도 범위: {int(df['year'].min())}년 ~ {int(df['year'].max())}년")
    
    if "review" in df.columns:
        st.info("📝 **분석에 사용되는 필드:** `review` 컬럼 (전처리 후 `clean` 컬럼으로 변환되어 사용됨)")

    if user_stopwords_set:
        st.caption(f"적용 중인 불용어: {', '.join(sorted(user_stopwords_set))}")
    
    st.dataframe(df_raw_processed if df_raw_processed is not None else df_raw, use_container_width=True)

# -------- 단순빈도분석 --------
with tab2:
    if len(df_filtered) > 0:
        st.subheader("단순 빈도 분석")
        if "year" in df_filtered.columns and not df_filtered["year"].isna().all():
            years_str = ", ".join(map(str, sorted(df_filtered["year"].dropna().unique())))
            st.caption(f"분석 년도: {years_str} | 리뷰 수: {len(df_filtered)}개")
        
        top_n = st.slider("상위 N개 단어 표시", min_value=10, max_value=50, value=30, step=5, key="word_freq_top_n")
        word_freq = calculate_word_frequency(df_filtered, top_n=top_n)
        
        # 빈도 결과 검증
        if word_freq.empty:
            st.warning("⚠️ 분석할 단어가 없습니다. 전처리 과정에서 모든 단어가 제거되었을 수 있습니다.")
            st.info("""
            **해결 방법:**
            - 전처리 과정에서 단어가 모두 제거되었을 수 있습니다.
            - 원본 데이터 탭에서 실제 리뷰 텍스트를 확인해주세요.
            - 사이드바에서 전처리 상태를 확인해주세요.
            """)
            # 디버깅 정보 표시
            if "clean" in df_filtered.columns:
                sample_texts = df_filtered["clean"].head(5).tolist()
                st.code(f"샘플 전처리된 텍스트 (상위 5개):\n{sample_texts}")
            if "review" in df_filtered.columns:
                sample_reviews = df_filtered["review"].head(3).tolist()
                st.code(f"샘플 원본 리뷰 (상위 3개):\n{sample_reviews}")
        else:
            # 빈도 데이터프레임
            freq_df = pd.DataFrame({
                "단어": word_freq.index.tolist(),
                "빈도": word_freq.values.tolist()
            })
            st.dataframe(freq_df, use_container_width=True)
            
            # Plotly로 시각화 (HTML 렌더링 - 한글 100% 보장)
            if not word_freq.empty:
                top_words_vis = word_freq.head(20)
                fig = go.Figure(data=go.Bar(
                    x=top_words_vis.values,
                    y=top_words_vis.index,
                    orientation='h',
                    marker=dict(color='steelblue')
                ))
                fig.update_layout(
                    title="단어 빈도 상위 20개",
                    xaxis_title="빈도",
                    yaxis_title="단어",
                    font=dict(family="Noto Sans KR, NanumGothic, sans-serif", size=12),
                    height=600,
                    showlegend=False
                )
                fig.update_yaxes(autorange="reversed")  # 상위 단어가 위에 오도록
                st.plotly_chart(fig, use_container_width=True)
        
        # 년도별 비교
        if "year" in df_filtered.columns and df_filtered["year"].nunique() > 1:
            st.subheader("년도별 상위 단어 비교")
            year_comparison = {
                year: calculate_word_frequency(df_filtered[df_filtered["year"] == year], top_n=10)
                for year in sorted(df_filtered["year"].dropna().unique())
            }
            if any(not freq.empty for freq in year_comparison.values()):
                comparison_df = pd.DataFrame(year_comparison)
                st.dataframe(comparison_df, use_container_width=True)
    else:
        st.warning("선택된 년도에 해당하는 데이터가 없습니다.")

# -------- TF-IDF --------
with tab3:
    if len(df_filtered) > 0:
        st.subheader("TF-IDF 상위 키워드")
        if "year" in df_filtered.columns and not df_filtered["year"].isna().all():
            years_str = ", ".join(map(str, sorted(df_filtered["year"].dropna().unique())))
            st.caption(f"분석 년도: {years_str} | 리뷰 수: {len(df_filtered)}개")
        
        # 성능 최적화: 큰 데이터셋의 경우 샘플링 옵션 제공
        if len(df_filtered) > 5000:
            st.info("⚠️ 데이터가 많아 TF-IDF 계산 시간이 오래 걸릴 수 있습니다. 샘플링을 사용하면 더 빠르게 분석할 수 있습니다.")
            use_sampling_tfidf = st.checkbox("샘플링 사용 (빠른 분석)", value=True, key="tfidf_use_sampling")
            if use_sampling_tfidf:
                sample_size_tfidf = st.slider("샘플 크기", min_value=1000, max_value=5000, value=min(3000, len(df_filtered)), step=500, key="tfidf_sample_size")
                df_tfidf = df_filtered.sample(n=min(sample_size_tfidf, len(df_filtered)), random_state=42).reset_index(drop=True)
                st.caption(f"📊 샘플링된 데이터: {len(df_tfidf)}개 리뷰 (전체 {len(df_filtered)}개 중)")
            else:
                df_tfidf = df_filtered
        else:
            df_tfidf = df_filtered
        
        with st.spinner("TF-IDF를 계산하는 중... (잠시만 기다려주세요)"):
            tfidf_mean, _ = calculate_tfidf(df_tfidf)
        
        if tfidf_mean.empty:
            st.warning("TF-IDF 분석 결과가 없습니다. 데이터를 확인해주세요.")
        else:
            tfidf_df = pd.DataFrame({
                "단어": tfidf_mean.index.tolist(),
                "TF-IDF 점수": tfidf_mean.values.tolist()
            })
            st.dataframe(tfidf_df, use_container_width=True)
            
            # Plotly로 시각화 (HTML 렌더링 - 한글 100% 보장)
            top_words = tfidf_mean.head(15)
            fig = go.Figure(data=go.Bar(
                x=top_words.values,
                y=top_words.index,
                orientation='h',
                marker=dict(color='coral')
            ))
            fig.update_layout(
                title="TF-IDF 상위 15개 키워드",
                xaxis_title="TF-IDF 점수",
                yaxis_title="단어",
                font=dict(family="Noto Sans KR, NanumGothic, sans-serif", size=12),
                height=500,
                showlegend=False
            )
            fig.update_yaxes(autorange="reversed")  # 상위 단어가 위에 오도록
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("선택된 년도에 해당하는 데이터가 없습니다.")

# -------- Sentiment --------
with tab4:
    if len(df_filtered) > 0:
        st.subheader("리뷰 감성 분류")
        if "year" in df_filtered.columns and not df_filtered["year"].isna().all():
            years_str = ", ".join(map(str, sorted(df_filtered["year"].dropna().unique())))
            st.caption(f"분석 년도: {years_str} | 리뷰 수: {len(df_filtered)}개")
        
        df_sentiment = calculate_sentiment(df_filtered)
        
        # 중복 컬럼 제거
        if df_sentiment.columns.duplicated().any():
            df_sentiment = df_sentiment.loc[:, ~df_sentiment.columns.duplicated()]
        
        # 표시할 컬럼 구성
        display_cols = ["review"] + [col for col in ["year", "title", "author"] if col in df_sentiment.columns]
        display_cols.extend(["sentiment_score", "sentiment"])
        display_cols = [col for col in display_cols if col in df_sentiment.columns]
        
        st.dataframe(df_sentiment[display_cols], use_container_width=True)

        col1, col2 = st.columns(2)
        with col1:
            sentiment_count = df_sentiment["sentiment"].value_counts()
            st.bar_chart(sentiment_count)
        
        with col2:
            if "author" in df_sentiment.columns:
                st.subheader("작성자별 감성 분포 (상위 10개)")
                author_sentiment = df_sentiment.groupby("author")["sentiment"].value_counts().unstack(fill_value=0).head(10)
                st.bar_chart(author_sentiment)
    else:
        st.warning("선택된 년도에 해당하는 데이터가 없습니다.")

# -------- Network --------
with tab5:
    # 폰트 검증 (sometrend 방식)
    if not KOREAN_FONT_PROP:
        st.warning("⚠️ 한글 폰트를 찾지 못했습니다. 네트워크 그래프의 노드 라벨 한글이 깨질 수 있습니다.")
        st.info("""
        **해결 방법:**
        - Streamlit Cloud에서는 `/usr/share/fonts/truetype/nanum/NanumGothic.ttf` 경로의 폰트를 자동으로 찾습니다.
        - 로컬 환경에서는 시스템 폰트(Malgun Gothic, AppleGothic)를 사용합니다.
        - 폰트가 없으면 네트워크 그래프의 한글 라벨이 정상적으로 표시되지 않을 수 있습니다.
        """)
    
    if len(df_filtered) > 0:
        st.subheader("단어 네트워크 분석 (TF-IDF + 빈도 분석 기반)")
        if "year" in df_filtered.columns and not df_filtered["year"].isna().all():
            years_str = ", ".join(map(str, sorted(df_filtered["year"].dropna().unique())))
            st.caption(f"분석 년도: {years_str} | 리뷰 수: {len(df_filtered)}개")
        
        # 성능 최적화: 큰 데이터셋의 경우 샘플링 옵션 제공
        if len(df_filtered) > 5000:
            st.info("⚠️ 데이터가 많아 분석 시간이 오래 걸릴 수 있습니다. 샘플링을 사용하면 더 빠르게 분석할 수 있습니다.")
            use_sampling = st.checkbox("샘플링 사용 (빠른 분석)", value=True, key="network_use_sampling")
            if use_sampling:
                sample_size = st.slider("샘플 크기", min_value=1000, max_value=5000, value=min(3000, len(df_filtered)), step=500, key="network_sample_size")
                df_network = df_filtered.sample(n=sample_size, random_state=42).reset_index(drop=True)
                st.caption(f"📊 샘플링된 데이터: {len(df_network)}개 리뷰 (전체 {len(df_filtered)}개 중)")
            else:
                df_network = df_filtered
        else:
            df_network = df_filtered
        
        # 네트워크 설정
        st.markdown("### ⚙️ 네트워크 설정")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            top_n_nodes = st.slider("표시할 노드 수", min_value=20, max_value=100, value=50, step=10, key="network_top_n_nodes",
                                  help="네트워크에 표시할 키워드 수입니다. 값이 클수록 더 많은 단어가 포함됩니다.")
        with col2:
            min_word_len = st.slider("최소 단어 길이", min_value=1, max_value=5, value=2, step=1, key="network_min_word_len",
                                   help="네트워크에 포함할 최소 단어 길이입니다. 값이 작을수록 더 많은 단어가 포함됩니다. (1~2 권장)")
        with col3:
            window_size = st.slider("연결 윈도우 크기", min_value=3, max_value=10, value=5, step=1, key="network_window_size",
                                  help="같은 문장 내에서 단어 간 연결 거리입니다. 기본값(5) 권장.")
        with col4:
            graph_style = st.selectbox("그래프 스타일", ["일반 스타일", "논문 Figure 스타일"], key="network_graph_style")
            centrality_type = st.selectbox("노드 크기 기준", ["연결 중심성", "매개 중심성", "근접 중심성", "페이지랭크", "빈도"], key="network_centrality_type")
            # 느린 중심성 계산 옵션 (큰 그래프의 경우)
            compute_all_centrality = st.checkbox("모든 중심성 계산 (느림)", value=False, key="network_compute_all", 
                                                help="매개 중심성과 근접 중심성은 계산 시간이 오래 걸립니다. 노드가 200개 이상이면 비활성화하는 것을 권장합니다.")

        # 네트워크 구축 (진행 상황 표시)
        with st.spinner("네트워크를 구축하는 중... (잠시만 기다려주세요)"):
            G, cent_df, centrality, keyword_scores, word_freq = build_word_network(
                df_network, min_word_length=min_word_len, top_n=top_n_nodes*2, 
                window_size=window_size, compute_all_centrality=compute_all_centrality
            )
        
        if not G.nodes():
            st.error("⚠️ **네트워크를 구성할 수 있는 키워드가 없습니다.**")
            st.info("""
            **설정 조정 방법:**
            
            위쪽의 **네트워크 설정** 섹션에서 다음을 확인해주세요:
            
            1. **최소 단어 길이**: 값이 너무 크면(예: 5) 단어가 필터링될 수 있습니다. **1~2로 낮춰보세요.**
            2. **표시할 노드 수**: 값이 너무 작으면 키워드가 부족할 수 있습니다. **20~50으로 설정해보세요.**
            3. **연결 윈도우 크기**: 기본값(5)을 유지하세요.
            
            **다른 해결 방법:**
            - 위의 **년도 필터**에서 더 많은 년도를 선택해보세요.
            - 데이터가 5,000개 이상이면 **샘플링 사용**을 해제하여 전체 데이터로 분석해보세요.
            - **단순빈도분석** 탭에서 실제로 분석된 단어가 있는지 확인해보세요.
            """)
            st.stop()
        else:
            # 상위 노드 선택
            top_nodes = cent_df.head(top_n_nodes)["word"].tolist()
            subG = G.subgraph(top_nodes)
            
            if subG.nodes():
                # 네트워크 메트릭 표시
                st.info(f"**네트워크 통계:** 노드 수: {len(subG.nodes())}개 | 엣지 수: {len(subG.edges())}개 | 평균 연결도: {2*len(subG.edges())/len(subG.nodes()):.2f}")
                
                # 중심성 타입에 따른 노드 크기 계산
                if centrality_type == "연결 중심성":
                    centrality_values = {w: cent_df[cent_df['word'] == w]['degree_centrality'].values[0] for w in subG.nodes()}
                elif centrality_type == "매개 중심성":
                    centrality_values = {w: cent_df[cent_df['word'] == w]['betweenness_centrality'].values[0] for w in subG.nodes()}
                elif centrality_type == "근접 중심성":
                    centrality_values = {w: cent_df[cent_df['word'] == w]['closeness_centrality'].values[0] for w in subG.nodes()}
                elif centrality_type == "페이지랭크":
                    centrality_values = {w: cent_df[cent_df['word'] == w]['pagerank'].values[0] for w in subG.nodes()}
                else:  # 빈도
                    centrality_values = {w: word_freq.get(w, 0) for w in subG.nodes()}
                
                # 노드 크기 정규화
                cent_values = list(centrality_values.values())
                max_cent, min_cent = (max(cent_values), min(cent_values)) if cent_values else (1, 0)
                
                # Matplotlib 네트워크 그래프 생성 (이미지와 동일한 스타일)
                fig, ax = plt.subplots(figsize=(14, 10), dpi=150)
                
                # Spring layout (force-directed layout)
                pos = nx.spring_layout(subG, seed=42, k=1.5, iterations=150)
                
                # 노드 크기 계산 (중심성 기반)
                if max_cent > min_cent:
                    node_sizes = [
                        300 + (centrality_values.get(w, 0) - min_cent) / (max_cent - min_cent) * 1500
                        for w in subG.nodes()
                    ]
                else:
                    node_sizes = [800] * len(subG.nodes())
                
                # 노드 색상 결정 (TF-IDF 기반 YlOrRd 스타일)
                if graph_style == "논문 Figure 스타일":
                    # 회색조 스타일
                    node_colors_list = []
                    for w in subG.nodes():
                        if max_cent > min_cent:
                            ratio = (centrality_values.get(w, 0) - min_cent) / (max_cent - min_cent)
                            gray_val = 1.0 - ratio  # 진한 회색이 중요도 높음
                            node_colors_list.append((gray_val, gray_val, gray_val))
                        else:
                            node_colors_list.append((0.5, 0.5, 0.5))
                else:
                    # TF-IDF 기반 색상 (YlOrRd 스타일: 노란색 -> 주황색 -> 빨간색/자주색)
                    tfidf_values = [keyword_scores.get(w, {}).get('tfidf', 0) * 100 for w in subG.nodes()]
                    tfidf_min, tfidf_max = min(tfidf_values) if tfidf_values else 0, max(tfidf_values) if tfidf_values else 1
                    node_colors_list = []
                    for w in subG.nodes():
                        tfidf_val = keyword_scores.get(w, {}).get('tfidf', 0) * 100
                        if tfidf_max > tfidf_min:
                            ratio = (tfidf_val - tfidf_min) / (tfidf_max - tfidf_min)
                            # YlOrRd 색상 팔레트 (노란색 -> 주황색 -> 빨간색/자주색)
                            if ratio < 0.5:
                                r = 1.0
                                g = 1.0 - ratio * 0.4  # 1.0 -> 0.8
                                b = ratio * 0.2  # 0.0 -> 0.1
                            else:
                                r = 1.0
                                g = 0.8 - (ratio - 0.5) * 1.6  # 0.8 -> 0.0
                                b = 0.1 - (ratio - 0.5) * 0.2  # 0.1 -> 0.0
                            node_colors_list.append((r, g, b))
                        else:
                            node_colors_list.append((1.0, 0.78, 0.0))  # 노란색
                
                # 엣지 그리기 (회색, 두께는 weight 기반)
                edge_widths = [min(subG[u][v].get('weight', 1) * 0.3, 2.0) for u, v in subG.edges()]
                nx.draw_networkx_edges(
                    subG, pos,
                    width=edge_widths,
                    alpha=0.4,
                    edge_color='gray',
                    ax=ax
                )
                
                # 노드 그리기 (원형, 색상, 크기)
                nx.draw_networkx_nodes(
                    subG, pos,
                    node_size=node_sizes,
                    node_color=node_colors_list,
                    alpha=0.9,
                    linewidths=0.5,
                    edgecolors='white',
                    ax=ax
                )
                
                # 노드 라벨 그리기 (한글 폰트 사용, 노드 안에 직접 표시)
                label_font = KOREAN_FONT_PROP if KOREAN_FONT_PROP else fm.FontProperties(family=plt.rcParams.get('font.family', 'sans-serif'))
                
                # 라벨을 노드 안에 그리기
                nodes_list = list(subG.nodes())
                for idx, (node, (x, y)) in enumerate(pos.items()):
                    # 노드 크기에 비례하여 폰트 크기 조정
                    node_size = node_sizes[idx]
                    fontsize = max(8, min(14, node_size / 100))
                    
                    # 텍스트 색상 검은색으로 통일
                    text_color = 'black'
                    
                    ax.text(x, y, node,
                           fontsize=fontsize,
                           fontproperties=label_font,
                           ha='center',
                           va='center',
                           color=text_color,
                           weight='bold')
                
                ax.set_aspect('equal')
                ax.axis('off')
                plt.tight_layout()
                
                st.markdown(f"### 단어 네트워크 (노드 크기: {centrality_type})")
                st.caption("💡 **네트워크 그래프**: 노드 크기는 중심성에 비례하며, 노드 색상은 TF-IDF 점수를 나타냅니다. (노란색: 낮음, 빨간색: 높음)")
                st.pyplot(fig, clear_figure=True)
                plt.close(fig)
                
                # 중심성 분석 결과
                st.subheader("네트워크 중심성 분석")
                # 매개 중심성과 근접 중심성이 계산되지 않은 경우 경고
                if not compute_all_centrality and len(G.nodes()) >= 200:
                    st.info("💡 매개 중심성과 근접 중심성은 계산 시간이 오래 걸려 기본값(0)으로 표시됩니다. 정확한 값을 보려면 '모든 중심성 계산' 옵션을 활성화하세요.")
                
                display_cent_df = cent_df.head(top_n_nodes)[['word', 'degree_centrality', 'betweenness_centrality', 
                                                             'closeness_centrality', 'pagerank', 'frequency', 'tfidf_score']]
                display_cent_df.columns = ['단어', '연결 중심성', '매개 중심성', '근접 중심성', 
                                          '페이지랭크', '빈도', 'TF-IDF 점수']
                st.dataframe(display_cent_df, use_container_width=True)
                
                # Plotly로 시각화 (HTML 렌더링 - 한글 100% 보장)
                top_15 = cent_df.head(15)
                fig2 = go.Figure()
                
                fig2.add_trace(go.Bar(
                    x=top_15['word'],
                    y=top_15['degree_centrality'],
                    name='연결 중심성',
                    marker_color='steelblue'
                ))
                
                if compute_all_centrality or len(G.nodes()) < 200:
                    fig2.add_trace(go.Bar(
                        x=top_15['word'],
                        y=top_15['betweenness_centrality'],
                        name='매개 중심성',
                        marker_color='lightgreen'
                    ))
                    fig2.add_trace(go.Bar(
                        x=top_15['word'],
                        y=top_15['closeness_centrality'],
                        name='근접 중심성',
                        marker_color='orange'
                    ))
                
                fig2.add_trace(go.Bar(
                    x=top_15['word'],
                    y=top_15['pagerank'],
                    name='페이지랭크',
                    marker_color='crimson'
                ))
                
                fig2.update_layout(
                    title='상위 15개 키워드의 다양한 중심성 비교',
                    xaxis_title='단어',
                    yaxis_title='중심성 점수',
                    font=dict(family="Noto Sans KR, NanumGothic, sans-serif", size=12),
                    barmode='group',
                    height=500,
                    xaxis=dict(tickangle=-45)
                )
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.warning("선택된 노드로 네트워크를 구성할 수 없습니다.")
    else:
        st.warning("선택된 년도에 해당하는 데이터가 없습니다.")
