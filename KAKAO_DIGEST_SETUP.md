# 카카오톡 나에게 보내기 설정

이 저장소는 매일 한국시간 오전 8시에 보안뉴스 RSS를 수집해 카카오톡 나와의 채팅으로 리포트를 보냅니다.

## 1. 카카오 개발자 설정

1. 카카오디벨로퍼스에서 애플리케이션을 생성합니다.
2. 카카오 로그인 Redirect URI를 등록합니다.
3. 동의항목에서 카카오톡 메시지 발송 권한(`talk_message`)을 활성화합니다.
4. 카카오 로그인으로 본인 계정에 동의하고 Refresh Token을 발급합니다.
5. 본인에게 메시지를 한 번 테스트 발송합니다.

## 2. GitHub Secrets 등록

저장소의 **Settings → Secrets and variables → Actions → New repository secret**에서 다음 값을 등록합니다.

| Secret | 값 |
|---|---|
| `KAKAO_REST_API_KEY` | 카카오 앱의 REST API 키 |
| `KAKAO_REFRESH_TOKEN` | 본인 계정에서 발급받은 Refresh Token |
| `KAKAO_CLIENT_SECRET` | 사용 중인 경우에만 등록 |

토큰과 키는 코드나 공개 이슈에 입력하지 않습니다.

## 3. 테스트

GitHub 저장소의 **Actions → Morning Kakao Security Digest → Run workflow**에서 수동 실행합니다.

성공하면 카카오톡의 **나와의 채팅**에 보안뉴스 리포트가 도착합니다.

## 4. 자동 실행 시간

워크플로는 GitHub Actions 기준 `23:00 UTC`에 실행됩니다. 한국시간으로는 매일 오전 8시입니다. GitHub Actions 스케줄은 상황에 따라 몇 분 지연될 수 있습니다.

## 수집 출처

- 보안뉴스 RSS
- CISA Cybersecurity Advisories RSS

RSS 원문을 요약한 참고용 리포트이며, 실제 대응 전에는 원문과 공식 공지를 확인해야 합니다.
