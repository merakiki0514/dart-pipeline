import os
import requests
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# ✅ [추가] 암호화 알고리즘(Fernet) 라이브러리 임포트
from cryptography.fernet import Fernet 

# 1. 환경변수 로드 (.env 파일에서 API 키 읽어오기)
load_dotenv()
API_KEY = os.getenv('DART_API_KEY')

# ✅ [추가] .env 파일에서 마스터 암호화 키 읽어오기
ENC_KEY = os.getenv('ENCRYPTION_KEY') 

# 🔄 [수정] 암호화 키가 없을 경우의 예외 처리 추가
if not API_KEY or not ENC_KEY:
    raise ValueError("API 키 또는 암호화 키를 찾을 수 없습니다. .env 파일을 확인해 주세요.")

# ✅ [추가] 암호화 및 복호화를 담당할 Fernet 객체 생성 (엔진 역할)
fernet = Fernet(ENC_KEY)


def fetch_dart_financial_data(corp_code: str, bsns_year: str, reprt_code: str):
    # [기존 로직 100% 동일하여 생략 없이 원본 유지]
    print(f"[{corp_code}] {bsns_year}년 데이터 수집을 시작합니다...")
    url = "https://opendart.fss.or.kr/api/fnlttSinglAcnt.json"
    
    params = {
        'crtfc_key': API_KEY,
        'corp_code': corp_code,  
        'bsns_year': bsns_year,  
        'reprt_code': reprt_code 
    }

    try:
        response = requests.get(url, params=params)
        response.raise_for_status() 
        data = response.json()
        
        if data.get('status') != '000':
            print(f"API 응답 에러 발생: {data.get('message')}")
            return None

        df = pd.DataFrame(data['list'])
        columns_to_keep = ['bsns_year', 'reprt_code', 'account_nm', 'thstrm_dt', 'thstrm_amount']
        df_cleaned = df[columns_to_keep].copy()
        df_cleaned['thstrm_amount'] = pd.to_numeric(df_cleaned['thstrm_amount'].str.replace(',', ''), errors='coerce').fillna(0)
        
        return df_cleaned

    except requests.exceptions.RequestException as e:
        print(f"네트워크 통신 에러 발생: {e}")
        return None

# 2. DB에 Data 적재
def load_data_to_postgres(df: pd.DataFrame):
    """
    Pandas DataFrame을 PostgreSQL에 적재하는 함수
    """
    db_user = os.getenv('POSTGRES_USER')
    db_pass = os.getenv('POSTGRES_PASSWORD')
    db_host = '127.0.0.1'
    db_port = '5432'
    db_name = os.getenv('POSTGRES_DB')
    
    db_url = f"postgresql+psycopg2://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}"
    engine = create_engine(db_url)
    
    # 🔄 [수정] 스키마 변경을 위해 기존 테이블을 삭제하고 다시 생성하는 DDL로 변경
    drop_table_query = "DROP TABLE IF EXISTS financial_statements;"
    create_table_query = """
    CREATE TABLE financial_statements (
        id SERIAL PRIMARY KEY,
        corp_code VARCHAR(8) NOT NULL,
        bsns_year VARCHAR(4) NOT NULL,
        reprt_code VARCHAR(5) NOT NULL,
        account_nm VARCHAR(50) NOT NULL,
        reference_date VARCHAR(50),
        amount TEXT, 
        ceo_ssn TEXT, -- ✅ [추가] 가상의 민감 데이터 (주민등록번호)를 담을 컬럼
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE (corp_code, bsns_year, reprt_code, account_nm)
    );
    """
    
    with engine.begin() as conn:
        conn.execute(text(drop_table_query)) # ✅ [추가] 기존 스키마 삭제
        conn.execute(text(create_table_query))
        
    df_to_insert = df.rename(columns={
        'thstrm_dt': 'reference_date',
        'thstrm_amount': 'amount'
    }).copy()
    
    df_to_insert['amount'] = df_to_insert['amount'].astype(str)
    
    df_to_insert = df_to_insert.drop_duplicates(
        subset=['corp_code', 'bsns_year', 'reprt_code', 'account_nm'], 
        keep='first' 
    )
    
    # ✅ [추가 시작: 애플리케이션 레벨 암호화 핵심 로직] =========================
    print("🔒 민감 데이터(대표자 주민번호) 암호화를 진행합니다...")
    mock_ssn = "700101-1234567" # 가상의 대표자 주민번호 평문
    
    # Fernet을 이용해 문자열을 바이트로 변환 후 암호화 -> 다시 문자열(Base64)로 디코딩
    encrypted_ssn = fernet.encrypt(mock_ssn.encode('utf-8')).decode('utf-8')
    
    # 암호화된 데이터를 DataFrame의 새 컬럼에 일괄 삽입
    df_to_insert['ceo_ssn'] = encrypted_ssn
    # =========================================================================
    
    try:
        df_to_insert.to_sql('financial_statements', engine, if_exists='append', index=False)
        print("✅ [SecOps] 암호화된 데이터가 성공적으로 PostgreSQL에 적재되었습니다!")
    except Exception as e:
        print(f"❌ 데이터 적재 중 에러 발생: {e}")

if __name__ == "__main__":
    SAMSUNG_CORP_CODE = "00126380"
    TARGET_YEAR = "2025"
    REPORT_CODE = "11014" 
    
    print("DART API에서 데이터를 가져오는 중...")
    financial_df = fetch_dart_financial_data(SAMSUNG_CORP_CODE, TARGET_YEAR, REPORT_CODE)
    
    if financial_df is not None:
        print("\n✅ [데이터 수집 완료 - DB 적재를 시작합니다]")
        financial_df['corp_code'] = SAMSUNG_CORP_CODE
        load_data_to_postgres(financial_df)
    else:
        print("데이터를 가져오지 못해 DB 적재를 취소합니다.")
