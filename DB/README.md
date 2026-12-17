# Supabase 설정

- 프로젝트: `saju-web` (ID `jcwibfpyzfbriuzhxvhj`), 서울 `ap-northeast-2`, Free 요금제
- 키는 여기에 적지 않는다. 앱은 publishable 키만 쓰며 `.env`에 둔다.

## 로그인 설정

기준은 [기술명세서 6.4](../docs/2_TECH_SPEC.md)이고, 실제 값은 [supabase/config.toml](supabase/config.toml)에 있다.

| 설정 | `config.toml`의 항목 | 값 |
|---|---|---|
| Email 로그인 | `auth.email.enabled` | 켬 |
| 익명 로그인, 전화 로그인 | `auth.enable_anonymous_sign_ins`, `auth.sms.enabled` | 끔 |
| Confirm email | `auth.email.enable_confirmations` | **끔** (MVP 예외) |
| 최소 비밀번호 길이 | `auth.minimum_password_length` | 8 |
| 필수 문자 | `auth.password_requirements` | `letters_digits` |
| CAPTCHA | `auth.captcha.enabled` | **끔** (MVP 예외) |
| Site URL | `auth.site_url` | `https://aiffel-saju-web.onrender.com` |
| Redirect 허용 목록 | `auth.additional_redirect_urls` | 비움 |

MVP 예외 두 가지는 실제 사용자를 받기 전에 켠다.

## 바꾸고 점검하는 방법

```powershell
supabase config diff --workdir DB --remote=jcwibfpyzfbriuzhxvhj
supabase config push --workdir DB --remote=jcwibfpyzfbriuzhxvhj
```

- `diff` 결과를 보고 승인받은 뒤에 `push`한다.
- `diff`에서 `"declared":true`인 차이만 `push`로 바뀐다. `remote_only`는 파일에 적지 않은 항목이며 그대로 남는다.
- 표와 보안 점검은 MCP `list_tables`, `get_advisors`로 한다.

## 표

MVP에는 표가 없다. 표를 추가할 때 지킬 규칙은 기술명세서 7장에 있다.
