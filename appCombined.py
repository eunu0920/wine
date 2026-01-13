# -*- coding: utf-8 -*-
import os
import streamlit as st
import pandas as pd
import numpy as np
import re
import networkx as nx
import requests
from io import StringIO, BytesIO

import matplotlib
matplotlib.use("Agg")   # ⭐ 반드시 pyplot 전에
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import matplotlib.patches as mpatches
from matplotlib import patheffects as pe
import platform
from collections import defaultdict
import tempfile
import shutil

from sklearn.feature_extraction.text import TfidfVectorizer

# Matplotlib for network visualization (Windows 환경용 - 한글 폰트 지원)

# Plotly for interactive charts (HTML rendering - 한글 100% 보장, 리눅스 환경 완벽 지원)
import plotly.graph_objects as go
import plotly.express as px

# 웹폰트 주입 (Streamlit UI용)
try:
    from web_fonts import inject_noto_sans_kr
except ImportError:
    def inject_noto_sans_kr():
        """web_fonts.py가 없을 경우 fallback"""
        pass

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
    except Exception as e:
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
    if system == "Windows":
        font_paths.extend([
            "C:/Windows/Fonts/malgun.ttf",
            "C:/Windows/Fonts/gulim.ttc",
        ])
    elif system == "Darwin":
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
                plt.rcParams["font.family"] = font_name
                plt.rcParams["font.sans-serif"] = [font_name, "DejaVu Sans", "Arial Unicode MS"]
                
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
                plt.rcParams["font.family"] = font_name
                plt.rcParams["font.sans-serif"] = [font_name, "Noto Sans KR", "DejaVu Sans", "Arial Unicode MS"]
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
                plt.rcParams["font.family"] = font_name
                plt.rcParams["font.sans-serif"] = [font_name, "NanumGothic", "DejaVu Sans", "Arial Unicode MS"]
                fm.fontManager.addfont(downloaded_path)
                fm._rebuild()  # Streamlit Cloud font cache rebuild
                font_found = True
        except Exception:
            pass
    
    # 폰트를 찾지 못한 경우 이름으로 시도
    if not font_found:
        try:
            system = platform.system()
            if system == "Windows":
                plt.rcParams["font.family"] = "Malgun Gothic"
            elif system == "Darwin":
                plt.rcParams["font.family"] = "AppleGothic"
            else:
                plt.rcParams["font.family"] = "NanumGothic"
            
            plt.rcParams["font.sans-serif"] = ["NanumGothic", "Malgun Gothic", "AppleGothic", "DejaVu Sans"]
            # 이름 기반 FontProperties 생성
            KOREAN_FONT_PROP = fm.FontProperties(family=plt.rcParams["font.family"])
        except Exception:
            # 최후의 수단: 기본 폰트
            plt.rcParams["font.family"] = "sans-serif"
            plt.rcParams["font.sans-serif"] = ["NanumGothic", "DejaVu Sans", "Arial Unicode MS"]
            KOREAN_FONT_PROP = fm.FontProperties(family="sans-serif")
    
    plt.rcParams["axes.unicode_minus"] = False


setup_korean_font()

# ---------------------------
# 1. 구글 시트에서 데이터 가져오기
# ---------------------------
SHEET_ID = "1eJleBF4ZczbCXCNb9zkCvbPO2ApKxSCGYJKmuvrLLBU"  # combined_reviews



@st.cache_data
def load_google_sheet(sheet_id: str) -> pd.DataFrame:
    """구글 시트에서 데이터를 가져옵니다(공개 상태 필요)."""
    urls = [
        f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv",
        f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv",
        f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid=0",
    ]
    for url in urls:
        try:
            response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
            response.raise_for_status()
            df = pd.read_csv(StringIO(response.text), encoding="utf-8")
            if not df.empty:
                return df
        except Exception:
            continue
    return pd.DataFrame()


def process_data(df_raw: pd.DataFrame) -> tuple[pd.DataFrame | None, pd.DataFrame | None]:
    """
    combined_reviews 시트 필드:
    - 소스 (Dailyshot/NaverBlog)
    - 작성일 (YYYY-MM-DD 등)
    - 글내용
    """
    if df_raw.empty:
        return None, None

    # 컬럼 탐색(견고하게)
    source_col = None
    date_col = None
    text_col = None

    for col in df_raw.columns:
        c = str(col).strip()
        if source_col is None and ("소스" in c or "source" in c.lower()):
            source_col = col
        if date_col is None and ("작성일" in c or "날짜" in c or "date" in c.lower()):
            date_col = col
        if text_col is None and ("글내용" in c or "내용" in c or "리뷰" in c or "텍스트" in c or "review" in c.lower()):
            text_col = col

    if source_col is None or date_col is None or text_col is None:
        st.error(
            "필수 컬럼(소스/작성일/글내용)을 찾을 수 없습니다. "
            f"현재 컬럼: {list(df_raw.columns)}"
        )
        return None, df_raw

    df = df_raw[[source_col, date_col, text_col]].copy()
    df = df.rename(columns={source_col: "source", date_col: "date", text_col: "review"})

    # 빈 글내용 제거
    df["review"] = df["review"].fillna("").astype(str)
    df = df[df["review"].str.strip().str.len() > 5].reset_index(drop=True)

    # year 추출
    dt = pd.to_datetime(df["date"].astype(str).str.strip(), errors="coerce", infer_datetime_format=True)
    df["year"] = dt.dt.year

    return df, df_raw


# ---------------------------
# 2. 전처리/불용어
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

def parse_stopwords_input(text) -> set[str]:
    """쉼표/줄바꿈으로 입력된 불용어를 set으로 파싱합니다."""
    if text is None:
        return set()
    s = str(text).strip()
    if not s:
        return set()
    parts = re.split(r"[,\n\r]+", s)
    return {p.strip() for p in parts if p and p.strip()}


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


def clean_text(text) -> str:
    """텍스트를 정제합니다."""
    if pd.isna(text) or text is None:
        return ""
    text = str(text)
    if not text or len(text.strip()) == 0:
        return ""
    text = re.sub(r"[^\w\s\uAC00-\uD7A3\u1100-\u11FF\u3130-\u318F]", " ", text)
    text = re.sub(r"\s+", " ", text)
    # 숫자만/1글자 토큰 제거 및 조사 제거
    words = []
    for w in text.split():
        if w and len(w) >= 2 and not re.match(r"^\d+$", w):
            cleaned_word = remove_particles(w)
            # 조사 제거 후에도 1글자 이상인 경우만 추가
            if len(cleaned_word) >= 2:
                words.append(cleaned_word)
    return " ".join(words).strip()


def remove_stopwords_from_clean_text(clean_text_str: str, stopwords_set: set[str]) -> str:
    """이미 정제된 clean 텍스트에서 불용어를 제거합니다."""
    # 공통 불용어 설정 파일에서 상시 불용어 가져오기
    ALWAYS_STOPWORDS = get_always_stopwords()
    stopwords_set = set(stopwords_set or set()) | ALWAYS_STOPWORDS
    lower_stop = {w.lower() for w in stopwords_set}

    if not stopwords_set:
        if clean_text_str is None or pd.isna(clean_text_str):
            return ""
        words = [w for w in str(clean_text_str).split() if w and len(w) >= 2 and w not in stopwords_set and w.lower() not in lower_stop]
        return " ".join(words).strip()
    if clean_text_str is None or pd.isna(clean_text_str):
        return ""
    s = str(clean_text_str).strip()
    if not s:
        return ""
    # 불용어 제거(대소문자 무관) + 1글자 토큰 제거
    words = [w for w in s.split() if w and len(w) >= 2 and w not in stopwords_set and w.lower() not in lower_stop]
    return " ".join(words).strip()





# ---------------------------
# 3. 분석 함수들 (wineNaver1.py와 동일 계열)
# ---------------------------
def calculate_tfidf(df_filtered: pd.DataFrame):
    """TF-IDF 계산 (메모리 최적화)"""
    n_docs = len(df_filtered)
    if n_docs > 5000:
        max_features = 10000
        min_df = max(1, int(n_docs * 0.0005))
        ngram_range = (1, 1)
    elif n_docs > 2000:
        max_features = 20000
        min_df = max(1, int(n_docs * 0.0005))
        ngram_range = (1, 1)
    elif n_docs > 1000:
        max_features = 30000
        min_df = 1
        ngram_range = (1, 1)
    else:
        max_features = 50000
        min_df = 1
        ngram_range = (1, 2)

    df_clean = df_filtered[df_filtered["clean"].str.len() > 0]
    if df_clean.empty:
        return pd.Series(dtype=float), None

    vectorizer = TfidfVectorizer(
        max_df=0.95,
        min_df=min_df,
        max_features=max_features,
        ngram_range=ngram_range,
        stop_words=None,
    )

    try:
        tfidf = vectorizer.fit_transform(df_clean["clean"])
    except ValueError as e:
        if "no terms remain" in str(e).lower() or "after pruning" in str(e).lower():
            for attempt_min_df in [2, 1]:
                try:
                    vectorizer = TfidfVectorizer(
                        max_df=0.95,
                        min_df=attempt_min_df,
                        max_features=max_features,
                        ngram_range=ngram_range,
                        stop_words=None,
                    )
                    tfidf = vectorizer.fit_transform(df_clean["clean"])
                    break
                except ValueError:
                    continue
            else:
                vectorizer = TfidfVectorizer(
                    max_df=0.95,
                    min_df=1,
                    max_features=None,
                    ngram_range=ngram_range,
                    stop_words=None,
                )
                tfidf = vectorizer.fit_transform(df_clean["clean"])
        else:
            raise

    feature_names = vectorizer.get_feature_names_out()
    valid_indices = []
    valid_names = []
    for i, name in enumerate(feature_names):
        if not re.match(r"^\d+$", str(name)):
            valid_indices.append(i)
            valid_names.append(name)

    if len(valid_indices) == 0:
        return pd.Series(dtype=float), vectorizer

    tfidf_mean = pd.Series(
        np.array(tfidf.mean(axis=0)).flatten()[valid_indices],
        index=valid_names,
    ).sort_values(ascending=False).head(20)

    return tfidf_mean, vectorizer


def extract_keywords_from_reviews(df_filtered: pd.DataFrame, min_word_length=2, top_n=100, stopwords_set=None):
    """리뷰에서 중요한 키워드 추출 (TF-IDF + 빈도 결합)"""
    # 불용어 집합 준비 (대소문자 무관 필터링)
    if stopwords_set is None:
        stopwords_set = set()
    ALWAYS_STOPWORDS = get_always_stopwords()
    all_stopwords = stopwords_set | ALWAYS_STOPWORDS
    lower_stop = {w.lower() for w in all_stopwords}
    
    tfidf_mean, _ = calculate_tfidf(df_filtered)
    # TF-IDF 키워드에서 불용어 제거
    if not tfidf_mean.empty:
        tfidf_keywords = set(
            kw for kw in tfidf_mean.head(50).index.tolist()
            if kw not in all_stopwords and kw.lower() not in lower_stop
        )
    else:
        tfidf_keywords = set()

    all_words = [
        w
        for text in df_filtered["clean"]
        for w in str(text).split()
        if len(w) >= min_word_length 
        and not re.match(r"^\d+$", w)
        and w not in all_stopwords 
        and w.lower() not in lower_stop
    ]
    if not all_words:
        return [], {}

    word_freq = pd.Series(all_words).value_counts()
    freq_keywords = set(word_freq.head(50).index.tolist())

    all_keywords = tfidf_keywords.union(freq_keywords)
    if not all_keywords:
        return [], {}

    keyword_scores = {
        kw: {
            "tfidf": float(tfidf_mean.get(kw, 0)),
            "freq": float(word_freq.get(kw, 0)),
            "combined": float(tfidf_mean.get(kw, 0)) * 0.6 + float(word_freq.get(kw, 0)) * 0.4,
        }
        for kw in all_keywords
    }

    selected_keywords = sorted(all_keywords, key=lambda x: keyword_scores[x]["combined"], reverse=True)[:top_n]
    return selected_keywords, keyword_scores


def build_word_network(df_filtered: pd.DataFrame, min_word_length=2, top_n=100, window_size=5, compute_all_centrality=False, stopwords_set=None):
    """단어 네트워크 구축 (키워드 기반)"""
    # 불용어 집합 준비
    if stopwords_set is None:
        stopwords_set = set()
    ALWAYS_STOPWORDS = get_always_stopwords()
    all_stopwords = stopwords_set | ALWAYS_STOPWORDS
    lower_stop = {w.lower() for w in all_stopwords}
    
    keywords, keyword_scores = extract_keywords_from_reviews(df_filtered, min_word_length, top_n, stopwords_set)
    keywords_set = set(keywords)
    
    # 키워드 집합에서도 불용어 제거 확인
    keywords_set = {kw for kw in keywords_set if kw not in all_stopwords and kw.lower() not in lower_stop}

    keyword_tokens = []
    for text in df_filtered["clean"]:
        words = str(text).split()
        filtered_words = [
            w for w in words 
            if w in keywords_set 
            and len(w) >= min_word_length
            and w not in all_stopwords
            and w.lower() not in lower_stop
        ]
        if filtered_words:
            keyword_tokens.append(filtered_words)

    edge_weights = defaultdict(int)
    word_freq_in_network = defaultdict(int)

    for doc in keyword_tokens:
        for word in doc:
            word_freq_in_network[word] += 1
        for i in range(len(doc)):
            for j in range(i + 1, min(i + window_size + 1, len(doc))):
                if doc[i] != doc[j]:
                    edge = tuple(sorted([doc[i], doc[j]]))
                    edge_weights[edge] += 1

    G = nx.Graph()
    for (u, v), weight in edge_weights.items():
        G.add_edge(u, v, weight=weight)

    if not G.nodes():
        empty_df = pd.DataFrame(
            columns=[
                "word",
                "degree_centrality",
                "betweenness_centrality",
                "closeness_centrality",
                "pagerank",
                "frequency",
                "tfidf_score",
            ]
        )
        return G, empty_df, {}, keyword_scores, word_freq_in_network

    for node in G.nodes():
        G.nodes[node]["frequency"] = word_freq_in_network.get(node, 0)
        G.nodes[node]["tfidf_score"] = keyword_scores.get(node, {}).get("tfidf", 0)
        G.nodes[node]["combined_score"] = keyword_scores.get(node, {}).get("combined", 0)

    try:
        degree_centrality = nx.degree_centrality(G)
        pagerank = nx.pagerank(G, max_iter=50)
    except Exception:
        degree_centrality = {node: 0.0 for node in G.nodes()}
        pagerank = {node: 0.0 for node in G.nodes()}

    if compute_all_centrality and len(G.nodes()) < 200:
        try:
            betweenness_centrality = nx.betweenness_centrality(G)
            closeness_centrality = nx.closeness_centrality(G)
        except Exception:
            betweenness_centrality = {node: 0.0 for node in G.nodes()}
            closeness_centrality = {node: 0.0 for node in G.nodes()}
    else:
        betweenness_centrality = {node: 0.0 for node in G.nodes()}
        closeness_centrality = {node: 0.0 for node in G.nodes()}

    nodes_list = list(G.nodes())
    cent_df = pd.DataFrame(
        {
            "word": nodes_list,
            "degree_centrality": [degree_centrality.get(n, 0) for n in nodes_list],
            "betweenness_centrality": [betweenness_centrality.get(n, 0) for n in nodes_list],
            "closeness_centrality": [closeness_centrality.get(n, 0) for n in nodes_list],
            "pagerank": [pagerank.get(n, 0) for n in nodes_list],
            "frequency": [word_freq_in_network.get(n, 0) for n in nodes_list],
            "tfidf_score": [keyword_scores.get(n, {}).get("tfidf", 0) for n in nodes_list],
        }
    ).sort_values("degree_centrality", ascending=False)

    return G, cent_df, degree_centrality, keyword_scores, word_freq_in_network


def calculate_word_frequency(df_filtered: pd.DataFrame, top_n=30, stopwords_set=None):
    """단순 빈도 분석"""
    # 불용어 집합 준비
    if stopwords_set is None:
        stopwords_set = set()
    ALWAYS_STOPWORDS = get_always_stopwords()
    all_stopwords = stopwords_set | ALWAYS_STOPWORDS
    lower_stop = {w.lower() for w in all_stopwords}
    
    all_words = [
        w for text in df_filtered["clean"] 
        for w in str(text).split() 
        if w 
        and not re.match(r"^\d+$", w)
        and w not in all_stopwords
        and w.lower() not in lower_stop
    ]
    if not all_words:
        return pd.Series(dtype=int)
    return pd.Series(all_words).value_counts().head(top_n)


def calculate_cooccurrence(df_filtered: pd.DataFrame, min_word_length=2, top_n_words=100, window_size=5):
    """
    공출현(Co-occurrence) 분석 수행
    같은 문장/문서에서 함께 나타나는 단어 쌍을 분석합니다.
    """
    # 텍스트를 단어 리스트로 변환
    documents = []
    for text in df_filtered["clean"]:
        if pd.isna(text) or not text:
            continue
        words = [w for w in str(text).split() 
                if len(w) >= min_word_length and not re.match(r'^\d+$', w)]
        if len(words) > 0:
            documents.append(words)
    
    if len(documents) == 0:
        return pd.DataFrame(), {}, {}
    
    # 단어 빈도 계산하여 상위 단어 선정
    word_freq = defaultdict(int)
    for doc in documents:
        for word in doc:
            word_freq[word] += 1
    
    # 상위 N개 단어 선택
    top_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:top_n_words]
    top_words_set = set([w[0] for w in top_words])
    
    # 공출현 행렬 생성 (윈도우 기반)
    cooccurrence_matrix = defaultdict(lambda: defaultdict(int))
    
    for doc in documents:
        # 문서 내 단어만 필터링
        filtered_words = [w for w in doc if w in top_words_set]
        
        # 윈도우 내 단어 쌍 생성
        for i in range(len(filtered_words)):
            for j in range(i + 1, min(i + window_size + 1, len(filtered_words))):
                word1, word2 = filtered_words[i], filtered_words[j]
                if word1 != word2:
                    # 정렬하여 무방향 그래프로 처리
                    pair = tuple(sorted([word1, word2]))
                    cooccurrence_matrix[pair[0]][pair[1]] += 1
    
    # 공출현 데이터프레임 생성
    cooccurrence_data = []
    for word1 in cooccurrence_matrix:
        for word2 in cooccurrence_matrix[word1]:
            count = cooccurrence_matrix[word1][word2]
            cooccurrence_data.append({
                'word1': word1,
                'word2': word2,
                'cooccurrence_count': count
            })
    
    if len(cooccurrence_data) == 0:
        return pd.DataFrame(), {}, word_freq
    
    cooccurrence_df = pd.DataFrame(cooccurrence_data)
    cooccurrence_df = cooccurrence_df.sort_values('cooccurrence_count', ascending=False)
    
    # 딕셔너리 형태로도 반환 (시각화용)
    cooccurrence_dict = {}
    for _, row in cooccurrence_df.iterrows():
        pair_key = tuple(sorted([row['word1'], row['word2']]))
        cooccurrence_dict[pair_key] = row['cooccurrence_count']
    
    return cooccurrence_df, cooccurrence_dict, word_freq


def calculate_sentiment(df_filtered: pd.DataFrame):
    """감성 점수 계산 (간단 사전 기반)"""
    positive_words = ["맛있", "좋", "최고", "추천", "부드럽", "행복"]
    negative_words = ["별로", "싫", "비추", "인위적", "달고", "버림"]

    def sentiment_score(text):
        if pd.isna(text) or text is None:
            return 0
        text = str(text)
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

    out = df_filtered.copy()
    out["sentiment_score"] = out["review"].apply(sentiment_score)
    out["sentiment"] = out["sentiment_score"].apply(lambda x: "긍정" if x > 0 else "부정" if x < 0 else "중립")
    return out


# ---------------------------
# 4. Streamlit UI
# ---------------------------
# st.set_page_config()는 반드시 첫 번째 Streamlit 명령이어야 함
st.set_page_config(layout="wide")

# 웹폰트 주입 (Streamlit UI용 - web_fonts.py 활용)
# st.set_page_config() 이후에 호출해야 함
inject_noto_sans_kr()

st.markdown(
    "<h1 style='font-size:2.25rem; line-height:1.2; margin:0 0 0.25rem 0;'>🧩 와인 데이터셋 분석결과</h1>",
    unsafe_allow_html=True,
)
st.caption("입력 시트: `combined_reviews` — 소스/년도 필터 후 wineNaver1.py와 동일 방식으로 분석합니다.")

df_raw = load_google_sheet(SHEET_ID)
if df_raw.empty:
    st.warning("구글 시트에서 데이터를 불러오지 못했습니다. 로컬 `combined_reviews.csv`로 대체 로드를 시도합니다.")
    try:
        df_raw = pd.read_csv("combined_reviews.csv", encoding="utf-8-sig")
    except Exception:
        try:
            df_raw = pd.read_csv("combined_reviews.csv", encoding="utf-8")
        except Exception as e:
            st.error("데이터를 불러올 수 없습니다. 구글 시트 공개 여부/네트워크 상태 또는 로컬 CSV를 확인해주세요.")
            st.caption(f"로컬 CSV 로드 오류: {e}")
            st.stop()

df, df_raw_processed = process_data(df_raw)
if df is None:
    st.error("데이터 처리 중 오류가 발생했습니다.")
    st.stop()

# ---- Sidebar: 데이터 필터 ----
st.sidebar.header("📊 데이터 정보")
st.sidebar.metric("총 글 수", len(df))

st.sidebar.header("🔎 필터")
source_option = st.sidebar.selectbox(
    "소스 선택",
    options=["전체", "Dailyshot", "NaverBlog"],
    index=0,
    key="combined_source_option",
)

available_years = sorted([int(y) for y in df["year"].dropna().unique().tolist() if pd.notna(y)])
selected_years = st.sidebar.multiselect(
    "년도 선택 (미선택 시 전체)",
    options=available_years,
    default=available_years,
    key="combined_years",
)

df_filtered = df.copy()
if source_option != "전체":
    # 소스 값은 시트/CSV마다 대소문자/공백이 섞일 수 있어 정규화 후 필터
    def _norm_source(v) -> str:
        return re.sub(r"\s+", "", str(v)).strip().lower()

    opt = _norm_source(source_option)
    if opt.startswith("daily"):
        df_filtered = df_filtered[df_filtered["source"].apply(lambda x: _norm_source(x).startswith("daily"))].copy()
    elif opt.startswith("naver"):
        df_filtered = df_filtered[df_filtered["source"].apply(lambda x: _norm_source(x).startswith("naver"))].copy()
    else:
        # 혹시 다른 값이 들어오면 완전 일치로 폴백
        df_filtered = df_filtered[df_filtered["source"].apply(_norm_source) == opt].copy()
if selected_years:
    df_filtered = df_filtered[df_filtered["year"].isin(selected_years)].copy()

st.sidebar.metric("필터 후 글 수", len(df_filtered))

# 디버그(필터 확인용): 실제 데이터에 존재하는 소스 값 표시
with st.sidebar.expander("소스 값 확인(디버그)", expanded=False):
    st.write("원본 소스 값 상위:")
    st.write(df["source"].astype(str).value_counts().head(10))

# ---- Sidebar: 불용어(적용 버튼) ----
st.sidebar.header("🧹 불용어 설정")
preset_stopwords = get_preset_stopwords()

if "combined_applied_preset_stopwords" not in st.session_state:
    st.session_state.combined_applied_preset_stopwords = []
if "combined_applied_stopwords_input" not in st.session_state:
    st.session_state.combined_applied_stopwords_input = ""

with st.sidebar.form("combined_stopwords_form", clear_on_submit=False):
    selected_preset_stopwords = st.multiselect(
        "자주 쓰는 불용어 선택",
        options=preset_stopwords,
        default=st.session_state.combined_applied_preset_stopwords,
        key="combined_stopwords_preset",
    )
    user_stopwords_input = st.text_area(
        "추가 불용어 직접 입력 (쉼표/줄바꿈 구분)",
        value=st.session_state.combined_applied_stopwords_input,
        placeholder="예: 진짜, 정말, 너무",
        key="combined_stopwords_text",
    )
    submitted = st.form_submit_button("적용")
    # 불용어 삭제 버튼 추가
    clear_submitted = st.form_submit_button("🗑️ 불용어 삭제", use_container_width=True)

if clear_submitted:
    # 모든 불용어 삭제 (기본 조사만 유지)
    clear_all_stopwords()
    st.session_state.combined_applied_preset_stopwords = []
    st.session_state.combined_applied_stopwords_input = ""
    st.sidebar.success("✅ 모든 불용어가 삭제되었습니다. (기본 조사는 유지됩니다)")
    st.rerun()

if submitted:
    st.session_state.combined_applied_preset_stopwords = selected_preset_stopwords
    st.session_state.combined_applied_stopwords_input = user_stopwords_input
    st.sidebar.success("불용어가 적용되었습니다.")

applied_stopwords_set = set(st.session_state.combined_applied_preset_stopwords) | parse_stopwords_input(
    st.session_state.combined_applied_stopwords_input
)

# ---- 전처리(clean) + 불용어 ----
df_filtered = df_filtered.copy()
df_filtered["clean"] = df_filtered["review"].apply(clean_text)
if applied_stopwords_set:
    df_filtered["clean"] = df_filtered["clean"].apply(lambda x: remove_stopwords_from_clean_text(x, applied_stopwords_set))
df_filtered = df_filtered[df_filtered["clean"].str.len() > 0].reset_index(drop=True)

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["📋 원본 데이터", "📈 단순빈도분석", "📊 TF-IDF", "🧠 감성 분석", "🕸 단어 네트워크", "🔗 Concor 분석"])

# -------- 원본 데이터 --------
with tab1:
    st.subheader("통합 원본 데이터(필터 적용 전)")
    st.caption(f"시트 URL: `https://docs.google.com/spreadsheets/d/{SHEET_ID}/edit?usp=sharing`")
    st.info("분석 기준 컬럼: `소스(source)`, `작성일(date)`, `글내용(review)`")
    if applied_stopwords_set:
        st.caption(f"적용 중인 불용어: {', '.join(sorted(applied_stopwords_set))}")
    st.dataframe(df_raw_processed if df_raw_processed is not None else df_raw, use_container_width=True)

    st.subheader("필터/전처리 후 분석 대상")
    st.caption(f"소스: {source_option} | 년도: {', '.join(map(str, selected_years)) if selected_years else '전체'} | 글 수: {len(df_filtered)}")
    st.dataframe(df_filtered[["source", "date", "year", "review", "clean"]].head(200), use_container_width=True)

# -------- 단순빈도분석 --------
with tab2:
    if len(df_filtered) > 0:
        st.subheader("단순 빈도 분석")
        top_n = st.slider("상위 N개 단어 표시", min_value=10, max_value=50, value=30, step=5, key="combined_word_freq_top_n")
        word_freq = calculate_word_frequency(df_filtered, top_n=top_n, stopwords_set=applied_stopwords_set)
        if word_freq.empty:
            st.warning("⚠️ 분석할 단어가 없습니다. 불용어/전처리 설정을 확인해주세요.")
        else:
            freq_df = pd.DataFrame({"단어": word_freq.index.tolist(), "빈도": word_freq.values.tolist()})
            st.dataframe(freq_df, use_container_width=True)
            
            # 다운로드 버튼: CSV
            csv_data = freq_df.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label="📥 단어 빈도 테이블 다운로드 (CSV)",
                data=csv_data,
                file_name="단어빈도분석.csv",
                mime="text/csv",
                key="download_word_freq_csv"
            )
            
            # Plotly로 시각화 (HTML 렌더링 - 한글 100% 보장)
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
            
            # 다운로드 버튼: 그래프 PNG
            try:
                img_bytes = fig.to_image(format="png", width=1200, height=800, scale=2)
                st.download_button(
                    label="📥 단어 빈도 그래프 다운로드 (PNG)",
                    data=img_bytes,
                    file_name="단어빈도분석_그래프.png",
                    mime="image/png",
                    key="download_word_freq_png"
                )
            except Exception as e:
                st.caption(f"그래프 다운로드 준비 중 오류: {e}")
    else:
        st.warning("⚠️ 분석할 데이터가 없습니다. 소스/년도 필터를 조정해보세요.")

# -------- TF-IDF --------
with tab3:
    if len(df_filtered) > 0:
        st.subheader("TF-IDF 상위 키워드")
        if len(df_filtered) > 5000:
            use_sampling_tfidf = st.checkbox("샘플링 사용 (빠른 분석)", value=True, key="combined_tfidf_use_sampling")
            if use_sampling_tfidf:
                sample_size_tfidf = st.slider(
                    "샘플 크기", min_value=1000, max_value=5000, value=min(3000, len(df_filtered)), step=500, key="combined_tfidf_sample_size"
                )
                df_tfidf = df_filtered.sample(n=min(sample_size_tfidf, len(df_filtered)), random_state=42).reset_index(drop=True)
            else:
                df_tfidf = df_filtered
        else:
            df_tfidf = df_filtered

        with st.spinner("TF-IDF를 계산하는 중..."):
            tfidf_mean, _ = calculate_tfidf(df_tfidf)
        if tfidf_mean.empty:
            st.warning("TF-IDF 분석 결과가 없습니다.")
        else:
            tfidf_df = pd.DataFrame({"단어": tfidf_mean.index.tolist(), "TF-IDF 점수": tfidf_mean.values.tolist()})
            st.dataframe(tfidf_df, use_container_width=True)
            
            # 다운로드 버튼: CSV
            csv_data = tfidf_df.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label="📥 TF-IDF 테이블 다운로드 (CSV)",
                data=csv_data,
                file_name="TF-IDF_분석.csv",
                mime="text/csv",
                key="download_tfidf_csv"
            )
            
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
            
            # 다운로드 버튼: 그래프 PNG
            try:
                img_bytes = fig.to_image(format="png", width=1200, height=800, scale=2)
                st.download_button(
                    label="📥 TF-IDF 그래프 다운로드 (PNG)",
                    data=img_bytes,
                    file_name="TF-IDF_분석_그래프.png",
                    mime="image/png",
                    key="download_tfidf_png"
                )
            except Exception as e:
                st.caption(f"그래프 다운로드 준비 중 오류: {e}")
    else:
        st.warning("⚠️ 분석할 데이터가 없습니다. 소스/년도 필터를 조정해보세요.")

# -------- Sentiment --------
with tab4:
    if len(df_filtered) > 0:
        st.subheader("리뷰 감성 분류")
        df_sentiment = calculate_sentiment(df_filtered)
        display_cols = ["source", "date", "year", "review", "sentiment_score", "sentiment"]
        st.dataframe(df_sentiment[display_cols], use_container_width=True)
        
        # 다운로드 버튼: CSV
        csv_data = df_sentiment[display_cols].to_csv(index=False, encoding='utf-8-sig')
        st.download_button(
            label="📥 감성 분석 결과 다운로드 (CSV)",
            data=csv_data,
            file_name="감성분석_결과.csv",
            mime="text/csv",
            key="download_sentiment_csv"
        )
        
        col1, col2 = st.columns(2)
        with col1:
            st.bar_chart(df_sentiment["sentiment"].value_counts())
        with col2:
            st.caption("소스별 감성 분포")
            st.bar_chart(df_sentiment.groupby("source")["sentiment"].value_counts().unstack(fill_value=0))
    else:
        st.warning("⚠️ 분석할 데이터가 없습니다. 소스/년도 필터를 조정해보세요.")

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
                df_network = df_filtered.sample(n=min(sample_size, len(df_filtered)), random_state=42).reset_index(drop=True)
                st.caption(f"📊 샘플링된 데이터: {len(df_network)}개 리뷰 (전체 {len(df_filtered)}개 중)")
            else:
                df_network = df_filtered
        else:
            df_network = df_filtered

        # 네트워크 설정 (wineDaily1.py와 동일)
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
            compute_all_centrality = st.checkbox("모든 중심성 계산 (느림)", value=False, key="network_compute_all",
                                                help="매개 중심성과 근접 중심성은 계산 시간이 오래 걸립니다. 노드가 200개 이상이면 비활성화하는 것을 권장합니다.")

        # 네트워크 구축 (진행 상황 표시)
        with st.spinner("네트워크를 구축하는 중... (잠시만 기다려주세요)"):
            G, cent_df, centrality, keyword_scores, word_freq = build_word_network(
                df_network, min_word_length=min_word_len, top_n=top_n_nodes*2,
                window_size=window_size, compute_all_centrality=compute_all_centrality,
                stopwords_set=applied_stopwords_set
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
            - 소스/년도 필터에서 더 많은 데이터를 포함해보세요.
            - 데이터가 5,000개 이상이면 **샘플링 사용**을 해제하여 전체 데이터로 분석해보세요.
            """)
            st.stop()
        else:
            top_nodes = cent_df.head(top_n_nodes)["word"].tolist()
            subG = G.subgraph(top_nodes)

            if subG.nodes():
                st.info(f"**네트워크 통계:** 노드 수: {len(subG.nodes())}개 | 엣지 수: {len(subG.edges())}개 | 평균 연결도: {2*len(subG.edges())/len(subG.nodes()):.2f}")

                if centrality_type == "연결 중심성":
                    centrality_values = {w: cent_df[cent_df['word'] == w]['degree_centrality'].values[0] for w in subG.nodes()}
                elif centrality_type == "매개 중심성":
                    centrality_values = {w: cent_df[cent_df['word'] == w]['betweenness_centrality'].values[0] for w in subG.nodes()}
                elif centrality_type == "근접 중심성":
                    centrality_values = {w: cent_df[cent_df['word'] == w]['closeness_centrality'].values[0] for w in subG.nodes()}
                elif centrality_type == "페이지랭크":
                    centrality_values = {w: cent_df[cent_df['word'] == w]['pagerank'].values[0] for w in subG.nodes()}
                else:
                    centrality_values = {w: word_freq.get(w, 0) for w in subG.nodes()}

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
                
                # 다운로드 버튼: 네트워크 그래프 PNG
                buf = BytesIO()
                fig.savefig(buf, format='png', dpi=300, bbox_inches='tight', facecolor='white')
                buf.seek(0)
                st.download_button(
                    label="📥 단어 네트워크 그래프 다운로드 (PNG)",
                    data=buf,
                    file_name="단어네트워크_그래프.png",
                    mime="image/png",
                    key="download_network_graph_png"
                )
                plt.close(fig)

                st.subheader("네트워크 중심성 분석")
                if not compute_all_centrality and len(G.nodes()) >= 200:
                    st.info("💡 매개 중심성과 근접 중심성은 계산 시간이 오래 걸려 기본값(0)으로 표시됩니다. 정확한 값을 보려면 '모든 중심성 계산' 옵션을 활성화하세요.")

                display_cent_df = cent_df.head(top_n_nodes)[['word', 'degree_centrality', 'betweenness_centrality',
                                                             'closeness_centrality', 'pagerank', 'frequency', 'tfidf_score']]
                display_cent_df.columns = ['단어', '연결 중심성', '매개 중심성', '근접 중심성',
                                          '페이지랭크', '빈도', 'TF-IDF 점수']
                st.dataframe(display_cent_df, use_container_width=True)
                
                # 다운로드 버튼: 중심성 분석 CSV
                csv_data = display_cent_df.to_csv(index=False, encoding='utf-8-sig')
                st.download_button(
                    label="📥 중심성 분석 테이블 다운로드 (CSV)",
                    data=csv_data,
                    file_name="네트워크_중심성분석.csv",
                    mime="text/csv",
                    key="download_centrality_csv"
                )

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
                
                # 다운로드 버튼: 중심성 비교 그래프 PNG
                try:
                    img_bytes = fig2.to_image(format="png", width=1200, height=800, scale=2)
                    st.download_button(
                        label="📥 중심성 비교 그래프 다운로드 (PNG)",
                        data=img_bytes,
                        file_name="중심성_비교_그래프.png",
                        mime="image/png",
                        key="download_centrality_png"
                    )
                except Exception as e:
                    st.caption(f"그래프 다운로드 준비 중 오류: {e}")
            else:
                st.warning("선택된 노드로 네트워크를 구성할 수 없습니다.")
    else:
        st.warning("⚠️ 분석할 데이터가 없습니다. 소스/년도 필터를 조정해보세요.")

# -------- Concor 분석 --------
with tab6:
    if len(df_filtered) > 0:
        st.subheader("🔗 공출현(Co-occurrence) 분석")
        st.caption("같은 문서에서 함께 나타나는 단어 쌍을 분석합니다.")
        
        # 설정
        col1, col2, col3 = st.columns(3)
        with col1:
            top_n_words = st.slider("분석할 상위 단어 수", min_value=50, max_value=300, value=100, step=10, key="concor_top_n")
        with col2:
            min_word_len = st.slider("최소 단어 길이", min_value=1, max_value=5, value=2, step=1, key="concor_min_len")
        with col3:
            window_size = st.slider("공출현 윈도우 크기", min_value=3, max_value=10, value=5, step=1, key="concor_window")
        
        # 공출현 분석 수행
        with st.spinner("공출현 분석을 수행하는 중..."):
            cooccurrence_df, cooccurrence_dict, word_freq = calculate_cooccurrence(
                df_filtered, 
                min_word_length=min_word_len,
                top_n_words=top_n_words,
                window_size=window_size
            )
        
        if cooccurrence_df.empty:
            st.warning("⚠️ 공출현 데이터가 없습니다. 필터를 조정하거나 데이터를 확인해주세요.")
        else:
            # 상위 공출현 단어쌍 표시
            st.markdown("### 상위 공출현 단어쌍")
            top_n_pairs = st.slider("표시할 상위 N개 쌍", min_value=10, max_value=100, value=30, step=10, key="concor_top_pairs")
            
            display_df = cooccurrence_df.head(top_n_pairs).copy()
            display_df.columns = ['단어1', '단어2', '공출현 횟수']
            st.dataframe(display_df, use_container_width=True)
            
            # Plotly로 히트맵 시각화 (상위 단어쌍)
            st.markdown("### 공출현 히트맵")
            top_pairs_for_heatmap = min(50, len(cooccurrence_df))
            top_cooc_df = cooccurrence_df.head(top_pairs_for_heatmap)
            
            # 단어 리스트 추출
            all_words_heatmap = sorted(set(top_cooc_df['word1'].tolist() + top_cooc_df['word2'].tolist()))
            
            if len(all_words_heatmap) > 0:
                # 공출현 행렬 생성
                cooc_matrix = np.zeros((len(all_words_heatmap), len(all_words_heatmap)))
                word_to_idx = {word: idx for idx, word in enumerate(all_words_heatmap)}
                
                for _, row in top_cooc_df.iterrows():
                    w1, w2 = row['word1'], row['word2']
                    if w1 in word_to_idx and w2 in word_to_idx:
                        idx1, idx2 = word_to_idx[w1], word_to_idx[w2]
                        cooc_matrix[idx1][idx2] = row['cooccurrence_count']
                        cooc_matrix[idx2][idx1] = row['cooccurrence_count']  # 대칭 행렬
                
                # 히트맵 생성
                fig_heatmap = go.Figure(data=go.Heatmap(
                    z=cooc_matrix,
                    x=all_words_heatmap,
                    y=all_words_heatmap,
                    colorscale='YlOrRd',
                    text=cooc_matrix.astype(int),
                    texttemplate='%{text}',
                    textfont={"size": 8},
                    hoverongaps=False
                ))
                fig_heatmap.update_layout(
                    title='공출현 행렬 히트맵 (상위 단어)',
                    xaxis_title='단어',
                    yaxis_title='단어',
                    font=dict(family="Noto Sans KR, NanumGothic, sans-serif", size=12),
                    height=700,
                    width=900
                )
                st.plotly_chart(fig_heatmap, use_container_width=True)
                
                # 다운로드 버튼: 히트맵 PNG
                try:
                    img_bytes = fig_heatmap.to_image(format="png", width=1400, height=1000, scale=2)
                    st.download_button(
                        label="📥 공출현 히트맵 다운로드 (PNG)",
                        data=img_bytes,
                        file_name="공출현_히트맵.png",
                        mime="image/png",
                        key="download_heatmap_png"
                    )
                except Exception as e:
                    st.caption(f"히트맵 다운로드 준비 중 오류: {e}")
            
            # 네트워크 그래프 시각화
            st.markdown("### 공출현 네트워크 그래프")
            top_n_network = st.slider("네트워크에 포함할 상위 N개 쌍", min_value=20, max_value=150, value=50, step=10, key="concor_network_pairs")
            
            # NetworkX 그래프 생성
            G_cooc = nx.Graph()
            
            # 상위 N개 쌍만 사용
            top_pairs = cooccurrence_df.head(top_n_network)
            for _, row in top_pairs.iterrows():
                w1, w2 = row['word1'], row['word2']
                weight = row['cooccurrence_count']
                G_cooc.add_edge(w1, w2, weight=weight)
            
            if len(G_cooc.nodes()) > 0:
                # 노드 크기는 연결도(degree)에 비례 (겹침 방지를 위해 크기 대폭 축소)
                node_sizes_dict = dict(G_cooc.degree())
                # 노드 크기를 작게 하여 겹침 최소화
                node_sizes = [150 + node_sizes_dict.get(node, 0) * 30 for node in G_cooc.nodes()]
                
                # 레이아웃 최적화 - 노드 간 거리를 크게 하여 겹침 방지
                num_nodes = len(G_cooc.nodes())
                
                # 노드 수에 따라 k 값 대폭 증가 (노드 간 최소 거리 보장)
                if num_nodes > 50:
                    k_value = 5.0  # 매우 큰 k 값으로 노드 분산
                elif num_nodes > 30:
                    k_value = 4.0
                else:
                    k_value = 3.0
                
                # 여러 레이아웃 알고리즘 시도하여 최적의 결과 선택
                # 1차: Spring layout (반복 횟수 증가)
                pos_spring = nx.spring_layout(G_cooc, seed=42, k=k_value, iterations=500)
                
                # 2차: Kamada-Kawai 레이아웃 (더 균등한 분포)
                try:
                    pos_kk = nx.kamada_kawai_layout(G_cooc)
                    # 두 레이아웃을 혼합 (Kamada-Kawai를 더 우선)
                    pos = {}
                    for node in G_cooc.nodes():
                        pos[node] = (pos_spring[node][0] * 0.3 + pos_kk[node][0] * 0.7,
                                    pos_spring[node][1] * 0.3 + pos_kk[node][1] * 0.7)
                except:
                    # Kamada-Kawai 실패 시 spring_layout만 사용, k 값 증가
                    pos = nx.spring_layout(G_cooc, seed=42, k=k_value * 1.5, iterations=500)
                
                # 3차: 노드 간 최소 거리 보장 (수동 조정)
                # 노드가 너무 가까우면 분산
                min_distance = 0.15  # 최소 거리 임계값
                for _ in range(20):  # 여러 번 반복하여 조정
                    for node1 in G_cooc.nodes():
                        for node2 in G_cooc.nodes():
                            if node1 != node2:
                                x1, y1 = pos[node1]
                                x2, y2 = pos[node2]
                                dist = np.sqrt((x1 - x2)**2 + (y1 - y2)**2)
                                if dist < min_distance and dist > 0:
                                    # 너무 가까우면 멀어지도록 조정
                                    angle = np.arctan2(y2 - y1, x2 - x1)
                                    push_distance = (min_distance - dist) * 0.5
                                    pos[node1] = (x1 - np.cos(angle) * push_distance,
                                                y1 - np.sin(angle) * push_distance)
                                    pos[node2] = (x2 + np.cos(angle) * push_distance,
                                                y2 + np.sin(angle) * push_distance)
                
                # 커뮤니티 감지 (Greedy Modularity Communities)
                try:
                    # NetworkX 2.x 이상
                    communities = list(nx.community.greedy_modularity_communities(G_cooc))
                except (AttributeError, ImportError):
                    try:
                        # NetworkX 1.x 또는 다른 경로
                        from networkx.algorithms.community import greedy_modularity_communities
                        communities = list(greedy_modularity_communities(G_cooc))
                    except:
                        # 커뮤니티 감지 실패 시 연결 기반 간단한 커뮤니티 감지
                        try:
                            # 연결된 컴포넌트를 커뮤니티로 사용
                            communities = list(nx.connected_components(G_cooc))
                            # 너무 큰 커뮤니티는 분할
                            final_communities = []
                            for comm in communities:
                                if len(comm) > 20:
                                    # 큰 커뮤니티는 무작위로 분할 (간단한 방법)
                                    comm_list = list(comm)
                                    final_communities.append(set(comm_list[:len(comm_list)//2]))
                                    final_communities.append(set(comm_list[len(comm_list)//2:]))
                                else:
                                    final_communities.append(comm)
                            communities = final_communities
                        except:
                            # 최후의 수단: 각 노드를 개별 커뮤니티로
                            communities = [{node} for node in G_cooc.nodes()]
                
                # Matplotlib로 그래프 그리기 (논문 스타일)
                fig_network, ax = plt.subplots(figsize=(16, 12), dpi=200, facecolor='white')
                
                # 커뮤니티(클러스터) 그리기 (노드보다 먼저 그려서 뒤에 배치)
                # 모든 클러스터를 사각형으로 표시
                for comm in communities:
                    if len(comm) > 1:  # 노드가 2개 이상인 커뮤니티만 표시
                        # 커뮤니티 내 노드들의 위치
                        comm_positions = [pos[node] for node in comm if node in pos]
                        if len(comm_positions) < 2:
                            continue
                        
                        # 커뮤니티 노드들의 좌표 계산
                        xs = [p[0] for p in comm_positions]
                        ys = [p[1] for p in comm_positions]
                        center_x = np.mean(xs)
                        center_y = np.mean(ys)
                        
                        # 최소/최대 좌표 계산 (사각형 경계)
                        min_x, max_x = min(xs), max(xs)
                        min_y, max_y = min(ys), max(ys)
                        
                        # 여유 공간 추가
                        padding = 0.25
                        width = (max_x - min_x) + 2 * padding
                        height = (max_y - min_y) + 2 * padding
                        
                        # 사각형 그리기 (검은색 테두리만)
                        rect = mpatches.Rectangle(
                            (center_x - width/2, center_y - height/2),
                            width, height,
                            fill=False,
                            edgecolor='black',
                            linewidth=2.0,
                            linestyle='-',
                            zorder=0  # 노드와 엣지 뒤에 그리기
                        )
                        ax.add_patch(rect)
                
                # 엣지 그리기 (검은색 선, 두께는 weight에 비례)
                edges = G_cooc.edges()
                edge_weights = [G_cooc[u][v].get('weight', 1) for u, v in edges]
                max_weight = max(edge_weights) if edge_weights else 1
                edge_widths = [0.5 + (w / max_weight) * 2.5 for w in edge_weights]  # 0.5 ~ 3.0
                
                for (u, v), width in zip(edges, edge_widths):
                    x1, y1 = pos[u]
                    x2, y2 = pos[v]
                    ax.plot([x1, x2], [y1, y2], 'k-', linewidth=width, alpha=0.6, zorder=1)
                
                # 노드 크기 조정 (직사각형 박스 크기 결정)
                base_width = 0.12
                base_height = 0.08
                node_widths = {}
                node_heights = {}
                
                for node in G_cooc.nodes():
                    degree = node_sizes_dict.get(node, 1)
                    # 연결도에 따라 박스 크기 조정
                    scale = 1.0 + (degree - 1) * 0.15
                    node_widths[node] = base_width * scale
                    node_heights[node] = base_height * scale
                
                # 노드 그리기 (직사각형 박스 형태)
                label_font = KOREAN_FONT_PROP if KOREAN_FONT_PROP else fm.FontProperties(family=plt.rcParams.get('font.family', 'sans-serif'))
                
                # 폰트 크기 설정 (150% 증가)
                base_fontsize = 10.5  # 7 * 1.5
                min_fontsize = 9  # 6 * 1.5
                max_fontsize = 13.5  # 9 * 1.5
                
                for node, (x, y) in pos.items():
                    w = node_widths[node]
                    h = node_heights[node]
                    
                    # 직사각형 박스 그리기 (흰색 배경, 검은색 테두리)
                    rect = mpatches.Rectangle(
                        (x - w/2, y - h/2), w, h,
                        linewidth=0.8,
                        edgecolor='black',
                        facecolor='white',
                        zorder=2
                    )
                    ax.add_patch(rect)
                    
                    # 텍스트 라벨 (노드 박스 안에 중앙 정렬)
                    degree = node_sizes_dict.get(node, 1)
                    fontsize = min(max_fontsize, max(min_fontsize, base_fontsize + (degree - 1) * 0.3))
                    
                    ax.text(x, y, node,
                           fontsize=fontsize,
                           fontproperties=label_font,
                           ha='center',
                           va='center',
                           color='black',
                           weight='normal',
                           zorder=3)
                
                ax.set_aspect('equal')
                ax.axis('off')
                ax.set_xlim([min(x for x, y in pos.values()) - 0.5, max(x for x, y in pos.values()) + 0.5])
                ax.set_ylim([min(y for x, y in pos.values()) - 0.5, max(y for x, y in pos.values()) + 0.5])
                plt.tight_layout()
                
                st.pyplot(fig_network, clear_figure=True)
                
                # 다운로드 버튼: 공출현 네트워크 그래프 PNG
                buf = BytesIO()
                fig_network.savefig(buf, format='png', dpi=300, bbox_inches='tight', facecolor='white')
                buf.seek(0)
                st.download_button(
                    label="📥 공출현 네트워크 그래프 다운로드 (PNG)",
                    data=buf,
                    file_name="공출현_네트워크_그래프.png",
                    mime="image/png",
                    key="download_cooccurrence_network_png"
                )
                plt.close(fig_network)
                
                st.caption("💡 **공출현 네트워크**: 노드 크기는 연결된 단어 수에 비례하며, 엣지 두께는 공출현 횟수에 비례합니다.")
                
                # 네트워크 통계
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("노드 수", len(G_cooc.nodes()))
                with col2:
                    st.metric("엣지 수", len(G_cooc.edges()))
                with col3:
                    if len(G_cooc.nodes()) > 0:
                        avg_degree = 2 * len(G_cooc.edges()) / len(G_cooc.nodes())
                        st.metric("평균 연결도", f"{avg_degree:.2f}")
            else:
                st.warning("네트워크를 구성할 수 없습니다.")
    else:
        st.warning("⚠️ 분석할 데이터가 없습니다. 소스/년도 필터를 조정해보세요.")
