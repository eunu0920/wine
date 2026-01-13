# -*- coding: utf-8 -*-
"""
공통 불용어 설정 파일
모든 분석 파일에서 공유하는 불용어 목록을 관리합니다.
"""

# 상시(기본) 불용어 + 조사 제거 (대소문자 무관 적용)
ALWAYS_STOPWORDS = {
    "있는",
    "NAVER",
    "Corp",
    "OpenStreetMap지도",
    "있습니다",
    "합니다",
    "그리고",
    "있어요",
    "데이타x",
    "하고",
    "범례부동산거리읍",
    "입니다",
    "com",
    "같은",
    "50m",
    "동시",
    "더보기",
    "amp",
    # 조사
    "은",
    "는",
    "이",
    "가",
    "를",
    "을",
    "의",
}

# 기본 프리셋 불용어 목록
DEFAULT_PRESET_STOPWORDS = [
    "진짜", "정말", "너무", "완전", "그냥", "약간", "조금", "매우", 
    "그리고", "근데", "그래서", "또", "엄청", "되게"
]

def get_always_stopwords():
    """상시 불용어 목록을 반환합니다."""
    return ALWAYS_STOPWORDS.copy()

def get_preset_stopwords():
    """프리셋 불용어 목록을 반환합니다."""
    return DEFAULT_PRESET_STOPWORDS.copy()

def add_stopword(word: str):
    """불용어를 추가합니다 (모든 파일에 적용)."""
    ALWAYS_STOPWORDS.add(word.strip())

def remove_stopword(word: str):
    """불용어를 제거합니다 (모든 파일에 적용)."""
    ALWAYS_STOPWORDS.discard(word.strip())

def clear_all_stopwords():
    """모든 사용자 추가 불용어를 제거합니다 (기본 조사는 유지)."""
    # 조사만 남기고 나머지 제거
    particles = {"은", "는", "이", "가", "를", "을", "의"}
    ALWAYS_STOPWORDS.clear()
    ALWAYS_STOPWORDS.update(particles)
