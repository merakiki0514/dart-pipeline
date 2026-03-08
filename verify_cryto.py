import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine
from cryptography.fernet import Fernet

# 1. 환경변수 및 암호화 키 로드
load_dotenv()
ENC_KEY = os.getenv('ENCRYPTION_KEY')
fernet = Fernet(ENC_KEY)

# 2. DB 접속 정보 로드 및 엔진 생성
db_user = os.getenv('POSTGRES_USER')
db_pass = os.getenv('POSTGRES_PASSWORD')
db_host = '127.0.0.1'
db_port = '5432'
db_name = os.getenv('POSTGRES_DB')

db_url = f"postgresql+psycopg2://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}"
engine = create_engine(db_url)

print("DB에서 암호화된 데이터를 불러오는 중...")

# 3. DB에서 데이터 조회 (Pandas read_sql 사용)
query = "SELECT corp_code, account_nm, ceo_ssn FROM financial_statements LIMIT 5;"
df_from_db = pd.read_sql(query, engine)

print("\n🔒 [DB에서 방금 꺼낸 데이터 (암호화 상태)]")
print(df_from_db)

# 4. 복호화 (Decryption) 진행
print("\n🔑 마스터 키를 이용해 복호화를 진행합니다...")
# 암호화된 문자열을 바이트로 변환 후 복호화 -> 다시 평문 문자열로 디코딩
df_from_db['decrypted_ssn'] = df_from_db['ceo_ssn'].apply(
    lambda x: fernet.decrypt(x.encode('utf-8')).decode('utf-8') if x else None
)

print("\n✅ [복호화 완료 데이터 (애플리케이션 메모리 상태)]")
print(df_from_db[['corp_code', 'account_nm', 'decrypted_ssn']])
