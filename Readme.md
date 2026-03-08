# 🔒 핀테크 재무 데이터 수집 및 암호화 보관 파이프라인

## 📌 프로젝트 개요
본 프로젝트는 금융감독원 OpenDART API를 활용하여 상장사의 핵심 재무 데이터를 수집하고, 데이터 베이스 적재 전 애플리케이션 레벨에서 민감 정보를 암호화하는 100% On-Premise 데이터 파이프라인입니다. 

클라우드 의존 없이 로컬 환경(Docker, PostgreSQL)에서 비용 효율적으로 구축되었으며, 외부 유출 시에도 데이터를 안전하게 보호하여 금융 데이터 무결성 보장과 기밀성(Confidentiality)을 달성하는 것을 최우선 목표로 설계되었습니다.

## 🏗️ 아키텍처 흐름 (Architecture Flow)

![Architecture](https://img.shields.io/badge/Architecture-Flow-blue?style=for-the-badge)

1. [Data API] OpenDART API 연동:** `requests`를 이용하여 타겟 기업의 분기/사업보고서 재무 데이터 JSON 호출
2. [Python] Data Processing:** `Pandas`를 활용하여 필요 계정명 필터링, 결측치 처리 및 중복 데이터(연결/개별 재무제표) 정제
3. [SecOps] Application-Level Encryption:** 대칭키 암호화 알고리즘(`cryptography` - Fernet)을 사용하여 파이썬 메모리 단에서 민감 정보(PII) 암호화 진행
4. [Local DB] PostgreSQL 적재:** `SQLAlchemy`를 통해 Docker 컨테이너 기반의 PostgreSQL에 암호화된 상태(Encryption at Rest)로 안전하게 데이터 최종 적재

## 🛠️ 기술 스택 (Tech Stack)
* Language: Python 3.10+ (Pandas, SQLAlchemy, python-dotenv)
* Security: Cryptography (Fernet Symmetric Encryption)
* Database: PostgreSQL 15 (Docker Compose)
* Infrastructure & OS: WSL2 (Ubuntu), Local On-Premise
* Automation: Linux Cron Scheduler

## 💡 주요 특징 (Key Features)
* 철저한 환경변수 분리: `.env` 파일을 활용하여 DART API Key 및 Database 접속 정보 하드코딩 원천 차단
* 데이터 무결성 보장 및 멱등성: DB 스키마에 복합 고유키(Composite Unique Key) 제약조건을 설정하여, 파이프라인 재실행 시에도 중복 적재 방지
* Encryption at Rest 구현: DB 관리자(DBA)나 악의적인 해커가 DB 인스턴스를 탈취하더라도, 애플리케이션 외부에 격리된 '마스터 키'가 없으면 민감 데이터를 복호화할 수 없는 강력한 보안 아키텍처 적용

## 🚀 실행 방법 (How to Run)

```bash
# 1. 저장소 클론 및 가상환경 세팅
git clone [repository_url]
cd dart_pipeline
python3 -m venv venv
source venv/bin/activate

# 2. 필수 라이브러리 설치
pip install -r requirements.txt

# 3. 환경변수(.env) 세팅 (API Key 및 DB 정보 입력)
nano .env 

# 4. DB 컨테이너 실행
docker compose up -d

# 5. 파이프라인 실행
python fetch_dart.py
