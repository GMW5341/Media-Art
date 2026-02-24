# Media Art Generator

프롬프트를 입력하면 AI가 미디어 아트 영상을 생성하는 웹 애플리케이션.

## 시작하기

### 1. 의존성 설치

```bash
pip install -r requirements.txt
```

### 2. API 키 설정

[Replicate](https://replicate.com)에 가입하고 API 토큰을 발급받으세요.

```bash
cp .env.example .env
```

`.env` 파일을 열고 `REPLICATE_API_TOKEN`을 본인의 토큰으로 교체:

```
REPLICATE_API_TOKEN=r8_your_actual_token_here
```

### 3. 실행

```bash
python app.py
```

브라우저에서 `http://localhost:5000` 으로 접속.

## 사용법

1. **프롬프트 입력**: 원하는 영상 장면을 한글 또는 영어로 묘사
2. **스타일 프리셋 선택**: 몽환적 공포, 추상적 와해, 시네마틱 초현실 등
3. **모델 선택**: Minimax, Wan, Hunyuan 중 선택
4. **생성**: "영상 생성하기" 버튼 클릭 (또는 Ctrl+Enter)

## 스타일 프리셋

| 프리셋 | 설명 |
|--------|------|
| 몽환적 공포 | 꿈 속에서 길을 잃은 듯한 기괴하고 음산한 분위기 |
| 추상적 와해 | 형태가 와해되고 비논리적으로 변형되는 추상 영상 |
| 시네마틱 초현실 | 영화적 촬영 기법의 초현실적 비주얼 |
| 유기적 악몽 | 유기적 형태의 비정형적 악몽 같은 세계 |
| 공허 명상 | 무한한 어둠 속 명상적이고 미니멀한 음산함 |

## 기술 스택

- **Backend**: Python / Flask
- **Frontend**: HTML, CSS, JavaScript (vanilla)
- **Video Generation**: Replicate API
