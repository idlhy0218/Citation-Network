# Citation Network Builder — 30초 소개 영상

이 데모는 독립적으로 실행됩니다. 개인 라이브러리, 볼트, API 또는 앱 설정 파일을 사용하지 않습니다. 로고는 프로젝트의 assets/logo_hi.png에서 가져왔습니다. 화면은 시연용으로 재구성했으며 논문과 연결 관계는 가상 데이터입니다.

## Windows에서 다시 만들기

Python 3.14와 Segoe UI 글꼴을 사용해 제작했습니다. 압축을 풀고 해당 폴더에서 PowerShell을 열어 실행하세요.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe film.py --preview
.\.venv\Scripts\python.exe film.py
~~~

마지막 명령은 score.wav와 Citation-Network-Builder-v2.mp4를 같은 폴더에 생성합니다. 같은 이름의 기존 결과물은 덮어씁니다. 영상은 1920×1080, 30 fps, H.264 + AAC 스테레오입니다.

## 편집 위치

- film.py의 names, titles, pos, edges에서 가상 서지 정보와 인용망을 바꿀 수 있습니다. edges의 각 쌍은 인용하는 논문과 인용된 논문의 순서입니다.
- intro는 논문 카드, demo와 graph 및 index는 앱 화면, workflow는 Obsidian과 Zotero 예시, end는 로고 장면입니다. render에서 장면 시간을 제어합니다.
- music.py의 score에서 배경음악과 효과음을 직접 합성합니다. 클릭 시각은 film.py의 cursor와 맞춰 주세요.
- logo.png는 교체 가능한 정사각형 로고입니다.
- 미리보기 명령은 주요 장면 10개를 preview.jpg로 저장합니다.
