# -*- coding: utf-8 -*-
import argparse
import re
from io import StringIO

import pandas as pd
import requests


DAILYSHOT_SHEET_ID = "1TJnAOqD2s59yjS3-htM67sLDrkdW1VrE77CX8iJiQkM"
NAVERBLOG_SHEET_ID = "1rAW3lgUrTasneyiH46FtOgYcp8pwr_UNm_hZ5SsRdGo"


def load_google_sheet_csv(sheet_id: str) -> pd.DataFrame:
    """구글 시트를 CSV로 로드합니다(시트가 공개 상태여야 함)."""
    urls = [
        f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv",
        f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv",
        f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid=0",
    ]
    last_exc = None
    for url in urls:
        try:
            r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
            r.raise_for_status()
            df = pd.read_csv(StringIO(r.text), encoding="utf-8")
            if not df.empty:
                return df
        except Exception as e:
            last_exc = e
    raise RuntimeError(f"구글 시트 로드 실패: {sheet_id} ({last_exc})")


def find_first_column(df: pd.DataFrame, candidates: list[str]) -> str | None:
    """후보 문자열을 포함하는 첫 컬럼명을 찾습니다(대소문자 무시)."""
    cols = list(df.columns)
    for cand in candidates:
        c_low = str(cand).lower()
        for col in cols:
            if c_low in str(col).lower():
                return col
    return None


def infer_date_output_pattern(sample_values: list[str]) -> str:
    """
    DailyShot '작성일'에서 가장 흔한 문자열 패턴을 추정합니다.
    반환값은 python strftime 포맷 문자열.

    인식 패턴:
    - YYYYMMDD
    - YYYY-MM-DD
    - YYYY/MM/DD
    - DD-MM-YYYY
    - DD/MM/YYYY
    - YYYY.MM.DD
    """
    patterns = [
        (re.compile(r"^\d{8}$"), "%Y%m%d"),
        (re.compile(r"^\d{4}-\d{2}-\d{2}$"), "%Y-%m-%d"),
        (re.compile(r"^\d{4}/\d{2}/\d{2}$"), "%Y/%m/%d"),
        (re.compile(r"^\d{2}-\d{2}-\d{4}$"), "%d-%m-%Y"),
        (re.compile(r"^\d{2}/\d{2}/\d{4}$"), "%d/%m/%Y"),
        (re.compile(r"^\d{4}\.\d{2}\.\d{2}$"), "%Y.%m.%d"),
    ]

    counts: dict[str, int] = {fmt: 0 for _, fmt in patterns}
    for v in sample_values:
        s = str(v).strip()
        if not s or s.lower() == "nan":
            continue
        for rx, fmt in patterns:
            if rx.match(s):
                counts[fmt] += 1
                break

    best_fmt = max(counts, key=lambda k: counts[k])
    # 표본에서 특정 패턴이 거의 없다면(=혼합/비정형), ISO로 통일
    if counts[best_fmt] == 0:
        return "%Y-%m-%d"
    return best_fmt


def normalize_dates_to_pattern(series: pd.Series, output_pattern: str) -> pd.Series:
    """다양한 날짜 문자열을 파싱해 output_pattern으로 포맷팅합니다."""
    # pandas가 추론하도록 최대한 맡김
    dt = pd.to_datetime(series.astype(str).str.strip(), errors="coerce", infer_datetime_format=True)
    out = dt.dt.strftime(output_pattern)
    # 파싱 실패한 값은 원문 유지(공백/NaN은 빈 문자열)
    original = series.astype(str).fillna("").str.strip()
    out = out.fillna(original)
    return out


def build_combined_dataframe(dailyshot_df: pd.DataFrame, naver_df: pd.DataFrame) -> pd.DataFrame:
    # DailyShot: (데이터소스구분="Dailyshot", 작성일, 글내용)
    daily_date_col = find_first_column(dailyshot_df, ["작성일", "날짜", "date"])
    daily_text_col = find_first_column(dailyshot_df, ["글내용", "내용", "텍스트", "리뷰", "review"])
    if daily_date_col is None or daily_text_col is None:
        raise ValueError(
            f"DailyShot에서 필수 컬럼을 찾지 못했습니다. date={daily_date_col}, text={daily_text_col}. "
            f"사용 가능한 컬럼: {list(dailyshot_df.columns)}"
        )

    daily = dailyshot_df[[daily_date_col, daily_text_col]].copy()
    daily.columns = ["작성일", "글내용"]
    daily["데이터소스구분"] = "Dailyshot"

    # NaverBlog: (데이터소스구분="NaverBlog", 날짜, 글내용) -> 작성일 포맷과 통일
    naver_date_col = find_first_column(naver_df, ["날짜", "작성일", "date"])
    naver_text_col = find_first_column(naver_df, ["글내용", "내용", "텍스트", "리뷰", "review"])
    if naver_date_col is None or naver_text_col is None:
        raise ValueError(
            f"NaverBlog에서 필수 컬럼을 찾지 못했습니다. date={naver_date_col}, text={naver_text_col}. "
            f"사용 가능한 컬럼: {list(naver_df.columns)}"
        )

    naver = naver_df[[naver_date_col, naver_text_col]].copy()
    naver.columns = ["작성일", "글내용"]  # 통합을 위해 날짜 -> 작성일로 통일
    naver["데이터소스구분"] = "NaverBlog"

    # DailyShot 작성일의 대표 포맷을 추정해서 Naver 날짜를 동일 포맷으로 변환
    sample = daily["작성일"].dropna().astype(str).str.strip()
    sample = sample[sample.str.len() > 0].head(200).tolist()
    output_pattern = infer_date_output_pattern(sample)
    naver["작성일"] = normalize_dates_to_pattern(naver["작성일"], output_pattern)

    # DailyShot 쪽도 파싱 가능하면 동일 포맷으로 한번 정규화(혼합 포맷 방지)
    daily["작성일"] = normalize_dates_to_pattern(daily["작성일"], output_pattern)

    combined = pd.concat([daily, naver], ignore_index=True)
    combined = combined[["데이터소스구분", "작성일", "글내용"]]

    # 공백/NaN 제거(글내용이 너무 짧은 행 제외는 선택사항이므로 여기서는 최소한만)
    combined["글내용"] = combined["글내용"].fillna("").astype(str)
    combined["작성일"] = combined["작성일"].fillna("").astype(str)
    return combined


def main():
    parser = argparse.ArgumentParser(description="DailyShot + NaverBlog 구글시트 데이터를 통합해 CSV 생성")
    parser.add_argument("--dailyshot_sheet_id", default=DAILYSHOT_SHEET_ID)
    parser.add_argument("--naverblog_sheet_id", default=NAVERBLOG_SHEET_ID)
    parser.add_argument("--output", default="combined_reviews.csv", help="출력 CSV 파일명")
    args = parser.parse_args()

    daily_df = load_google_sheet_csv(args.dailyshot_sheet_id)
    naver_df = load_google_sheet_csv(args.naverblog_sheet_id)

    combined = build_combined_dataframe(daily_df, naver_df)
    combined.to_csv(args.output, index=False, encoding="utf-8-sig")
    print(f"✅ 저장 완료: {args.output} (rows={len(combined)})")
    print("컬럼:", ", ".join(combined.columns.tolist()))


if __name__ == "__main__":
    main()

