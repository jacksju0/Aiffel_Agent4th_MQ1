# 사주팔자 웹 앱

생년월일시를 입력하면 사주 네 기둥과 오행 개수, 짧은 풀이를 보여 주는 웹 앱입니다. AIFFEL Agent 4기 MQ1 프로젝트입니다.

# 1. 배포 URL

**https://aiffel-saju-web.onrender.com**

- 무료 서버라서 15분 동안 접속이 없으면 잠듭니다. 그 뒤 첫 접속에는 약 1분이 걸립니다.
- 시연과 테스트용입니다. 예고 없이 중단되거나 계정이 삭제될 수 있습니다.

# 2. APP 소개

사주 용어를 잘 모르는 사람도 가볍게 볼 수 있도록 만들었습니다. 네 기둥의 한자에는 한글을 함께 적었습니다. 가입한 사용자만 쓸 수 있습니다.

| 기능 | 내용 |
|---|---|
| 가입, 로그인 | 이메일과 비밀번호를 씁니다 |
| 네 기둥 | 연주, 월주, 일주, 시주를 한자와 한글로 보여 줍니다. 연주는 입춘, 월주는 절기가 드는 시각을 기준으로 바뀝니다 |
| 오행 개수 | 목, 화, 토, 금, 수가 몇 개인지 세고, 많거나 부족한 오행을 설명합니다 |
| 풀이 | 일간(일주의 첫 글자)에 따라 성격, 재물, 직업, 애정을 설명합니다. 미리 쓴 문구를 쓰므로 같은 입력에는 항상 같은 결과가 나옵니다 |

**알아 둘 점**

- 풀이는 재미로 보는 참고용입니다. 중요한 결정의 근거로 쓰지 마세요.
- 생년월일시와 사주 결과는 저장하지 않습니다. 회원 정보(이메일, 비밀번호 해시)만 Supabase에 보관합니다.
- 양력만 입력할 수 있습니다. 출생지에 따른 시간 차이와 과거 서머타임은 보정하지 않습니다.
- 이메일 확인, 비밀번호 찾기, CAPTCHA가 없습니다. 실제 사용자를 받기 전에 [체크리스트 6장](docs/4_FINAL_CHECKLIST.md)을 끝내야 합니다.

**사용한 기술:** Python 3.14, FastAPI, Jinja2, lunar-python(사주 계산), Supabase Auth(로그인), Render(배포)

# 3. APP 사용 방법

화면은 가입, 로그인, 입력, 결과 네 개입니다. 아래 캡처의 이메일과 생년월일시는 예시로 넣은 값입니다.

## 3.1 가입

1. [배포 URL](https://aiffel-saju-web.onrender.com)에 접속하면 로그인 화면이 나옵니다. 아래쪽의 **가입하기**를 누릅니다.
2. 이메일과 비밀번호를 입력합니다. 비밀번호는 8자 이상이며 영문과 숫자를 모두 넣어야 합니다.
3. 수집 항목을 확인하고 동의에 체크한 뒤 **가입하기**를 누릅니다.

가입하면 바로 로그인되어 입력 화면으로 이동합니다. 비밀번호를 잊으면 되찾을 수 없으니 기억해 두세요.

<img src="docs/images/01_signup.png" alt="가입 화면. 이메일, 비밀번호, 비밀번호 확인 칸과 동의 체크박스, 가입하기 버튼이 있다" width="480">

## 3.2 로그인

이미 가입했다면 이메일과 비밀번호를 입력하고 **로그인**을 누릅니다.

<img src="docs/images/02_login.png" alt="로그인 화면. 이메일과 비밀번호 칸, 로그인 버튼이 있다" width="480">

## 3.3 생년월일시 입력

1. **생년월일**을 양력으로 입력합니다. 1900년 2월 5일부터 오늘까지 쓸 수 있습니다.
2. **태어난 시간**을 입력합니다. 모르면 **시간 모름**에 체크합니다.
3. **성별**을 고릅니다. 결과 화면에 표시만 하고 풀이에는 쓰지 않습니다.
4. **사주 보기**를 누릅니다.

<img src="docs/images/03_input.png" alt="입력 화면. 생년월일, 태어난 시간, 시간 모름, 성별 칸과 사주 보기 버튼이 있다" width="480">

## 3.4 결과 확인

네 기둥, 오행 개수, 풀이를 차례로 봅니다. 시간 모름을 골랐다면 시주를 뺀 세 기둥만 나옵니다.

- **다시 입력**을 누르면 입력 화면으로 돌아갑니다.
- 다 썼으면 오른쪽 위의 **로그아웃**을 누릅니다.

<img src="docs/images/04_result.png" alt="결과 화면. 네 기둥, 오행 개수, 성격·재물·직업·애정 풀이와 다시 입력 버튼이 있다" width="480">

## 3.5 문의와 탈퇴

[GitHub Issues](https://github.com/jacksju0/Aiffel_Agent4th_MQ1/issues)에 남겨 주세요. 누구나 볼 수 있는 곳이므로 이메일 같은 개인정보는 적지 마세요.

# 4. github 폴더 구조

```text
Aiffel_Agent4th_MQ1/
├── front/                    화면
│   ├── templates/            HTML 템플릿 (가입, 로그인, 입력, 결과, 오류)
│   └── static/               style.css, app.js
├── back/                     서버 (FastAPI)
│   ├── main.py               앱 생성, 오류 화면, 상태 확인 주소
│   ├── config.py             환경 변수
│   ├── routes.py             화면 주소 처리, 입력값 검사
│   ├── auth.py               로그인, 쿠키
│   ├── security.py           요청 출처 검사, 보안 헤더
│   ├── saju/
│   │   ├── calculator.py     네 기둥과 오행 계산
│   │   ├── interpreter.py    풀이 문구 선택
│   │   └── texts.json        풀이 문구
│   └── tests/                자동 테스트
├── DB/                       Supabase 설정
│   ├── README.md             설정값과 점검 방법
│   └── supabase/config.toml  로그인 설정
├── docs/                     계획 문서
│   ├── README.md             문서 목록과 작업 인덱스
│   ├── 1_PRD.md              기획
│   ├── 2_TECH_SPEC.md        기술명세
│   ├── 3_WORK_UNITS.md       작업 순서
│   ├── 4_FINAL_CHECKLIST.md  최종 점검
│   ├── handoff/              작업 단계별 인계 문서 (M1~M6)
│   └── images/               이 README에 쓰는 화면 캡처
├── .env.example              환경 변수 이름
├── .mcp.json                 Claude Code의 MCP 설정
├── CLAUDE.md                 Claude Code 작업 규칙
├── pyproject.toml, uv.lock   패키지 목록
└── .python-version           Python 버전
```

서버는 하나만 실행합니다. `back/`의 FastAPI가 `front/`의 템플릿을 읽어 화면을 만듭니다.

# 5. 로컬에서 실행하기

## 5.1 필요한 것

- [Git](https://git-scm.com/)과 [uv](https://docs.astral.sh/uv/getting-started/installation/). Python 3.14는 없으면 uv가 설치합니다.
- Supabase 프로젝트. 새로 만들었다면 [DB/README.md](DB/README.md)의 로그인 설정을 먼저 적용합니다. 특히 Confirm email을 꺼야 가입이 됩니다.

## 5.2 실행 방법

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

## 5.3 테스트

```powershell
uv run pytest
```

자동 테스트는 가짜 Supabase를 쓰므로 실제 계정을 만들지 않습니다.

## 5.4 실행이 안 될 때

| 증상 | 확인할 것 |
|---|---|
| "환경 변수가 없거나 형식이 맞지 않습니다" | 함께 나온 이름의 값을 `.env`에서 확인합니다 |
| "허용되지 않은 요청입니다"(403) | 주소창이 `APP_BASE_URL`과 같은지 확인합니다 |
| "지금은 로그인 서비스를 쓸 수 없습니다" | Supabase 주소와 키, 프로젝트가 멈추지 않았는지 확인합니다 |
| 8000번 포트를 이미 쓰고 있음 | 먼저 켜 둔 서버를 끕니다 |

# 6. 배포 방법

Render의 Web Service(Free)로 배포합니다. 설정값은 [기술명세서 10장](docs/2_TECH_SPEC.md)에 있습니다. 자동 배포를 껐으므로 `main`에 push해도 바로 반영되지 않고, Render에서 직접 배포해야 합니다.
