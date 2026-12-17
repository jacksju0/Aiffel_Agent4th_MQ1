# 사주팔자 웹 앱 MVP

가입한 사용자만 쓸 수 있는 사주팔자 웹 앱입니다. 생년월일시를 입력하면 네 기둥(연주, 월주, 일주, 시주)과 오행 개수, 간단한 풀이를 보여 줍니다. AIFFEL Agent 4기 MQ1 프로젝트입니다.

- 배포 주소: https://aiffel-saju-web.onrender.com (시연용. 15분 동안 접속이 없으면 잠들어 다음 첫 접속에 약 1분이 걸립니다)
- 풀이는 재미와 참고용입니다.
- 생년월일시와 결과는 저장하지 않습니다. 회원 정보(이메일, 비밀번호 해시)만 Supabase에 보관합니다.
- 시연과 테스트용입니다. 이메일 확인, 비밀번호 찾기, CAPTCHA가 없으므로 실제 사용자를 받기 전에 [체크리스트 6장](docs/4_FINAL_CHECKLIST.md)을 끝내야 합니다.

## 필요한 것

- [Git](https://git-scm.com/)과 [uv](https://docs.astral.sh/uv/getting-started/installation/). Python 3.14는 없으면 uv가 설치합니다.
- Supabase 프로젝트. 새로 만들었다면 [DB/README.md](DB/README.md)의 로그인 설정을 먼저 적용합니다. 특히 Confirm email을 꺼야 가입이 됩니다.

## 실행 방법

명령은 PowerShell 기준이며 모두 repo 루트에서 실행합니다.

1. 코드를 받고 패키지를 설치합니다.

   ```powershell
   git clone https://github.com/jacksju0/Aiffel_Agent4th_MQ1.git
   cd Aiffel_Agent4th_MQ1
   uv sync
   ```

2. 환경 변수 파일을 만들고 값을 채웁니다. 이미 `.env`가 있으면 건너뜁니다.

   ```powershell
   Copy-Item .env.example .env
   notepad .env
   ```

   | 이름 | 값 |
   |---|---|
   | `APP_ENV` | `local` |
   | `APP_BASE_URL` | `http://localhost:8000` |
   | `SUPABASE_URL` | Supabase 프로젝트 주소 |
   | `SUPABASE_PUBLISHABLE_KEY` | `sb_publishable_`로 시작하는 키 |

   `.env`는 커밋하지 않습니다. secret 키(`sb_secret_…`, `service_role`)는 넣지 않습니다.

3. 서버를 켭니다. 끌 때는 `Ctrl+C`를 누릅니다.

   ```powershell
   uv run uvicorn back.main:app --reload --port 8000
   ```

4. 브라우저에서 **`http://localhost:8000`** 으로 접속합니다. `127.0.0.1`로 접속하면 가입과 로그인이 403으로 거절됩니다.

## 테스트

```powershell
uv run pytest
```

자동 테스트는 가짜 Supabase를 쓰므로 실제 계정을 만들지 않습니다.

## 실행이 안 될 때

| 증상 | 확인할 것 |
|---|---|
| "환경 변수가 없거나 형식이 맞지 않습니다" | 함께 나온 이름의 값을 `.env`에서 확인합니다 |
| "허용되지 않은 요청입니다"(403) | 주소창이 `APP_BASE_URL`과 같은지 확인합니다 |
| "지금은 로그인 서비스를 쓸 수 없습니다" | Supabase 주소와 키, 프로젝트가 멈추지 않았는지 확인합니다 |
| 8000번 포트를 이미 쓰고 있음 | 먼저 켜 둔 서버를 끕니다 |

## 배포

Render의 Web Service(Free)로 배포합니다. 설정값은 [기술명세서 10장](docs/2_TECH_SPEC.md)에 있습니다. 자동 배포를 껐으므로 `main`에 push해도 바로 반영되지 않고, Render에서 직접 배포해야 합니다.

## 폴더와 문서

| 위치 | 내용 |
|---|---|
| `front/` | 화면(템플릿, CSS, JavaScript) |
| `back/` | FastAPI 서버, 사주 계산, 테스트 |
| `DB/` | Supabase 설정 |
| [docs/](docs/README.md) | 기획, 기술명세, 작업 순서, 체크리스트 |
