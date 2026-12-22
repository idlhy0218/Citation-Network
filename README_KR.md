<div align="center">
  <img src="assets/logo.png" width="160" alt="Citation Network Logo" />
  <h1>Citation Network Builder</h1>
  <p>
    <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
    <img src="https://img.shields.io/badge/version-1.2.2-186454?style=flat-square" alt="Version">
    <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey?style=flat-square" alt="Platform">
  </p>
  <p>
    <b>Zotero에 저장된 논문들의 인용 관계를 OpenAlex로 자동 분석하여,<br>Obsidian 상호 연결 노트 및 데스크톱 인터랙티브 2D 인용망 그래프로 시각화해주는 연구용 도구입니다.</b>
  </p>
</div>

<p align="center">
  <img src="assets/demo.gif" width="800" alt="Zotero 컬렉션에서 인용망을 만들고 Obsidian 노트 사이를 이동하는 모습" />
  <br>
  <a href="https://github.com/idlhy0218/Citation-Network/raw/refs/heads/main/promo/v2/Citation-Network-Builder-v2.mp4">소리 있는 30초 소개 영상 다운로드 (MP4, 1080p)</a>
</p>

**Windows x64** — [휴대용 실행 파일 다운로드](https://github.com/idlhy0218/Citation-Network/releases/download/v1.2.2/Citation-Network-1.2.2-windows-x64.exe) · 쓰기 가능한 전용 폴더에서 실행하세요. 설정과 캐시는 실행 파일 옆에 저장됩니다. 아래 설치 과정은 소스 실행용입니다.

노드 위에 마우스를 올리면 화면 폭과 글자 크기에 맞춰 논문 정보가 표시됩니다. 드래그 중에는 해당 노드와 직접 연결된 선만 움직입니다. 노드 100개 또는 연결선 300개를 초과하는 그래프는 놓은 위치를 유지하며 **Layout**을 누르면 재배치됩니다.

---

## 3단계 빠른 시작 가이드 (Quick Start)

### 1단계: 파이썬 및 패키지 설치
1. [python.org](https://python.org)에서 **Python 3.9 이상**을 다운로드하여 설치합니다.
   > [!IMPORTANT]
   > 윈도우 설치 시 설치 창 맨 아래의 **"Add python.exe to PATH"** 체크박스를 반드시 체크하세요.
2. 터미널(또는 명령 프롬프트)을 열고 프로그램 폴더로 이동한 뒤 아래 명령어를 입력합니다:
   ```bash
   pip install -r requirements.txt
   ```

### 2단계: 환경 설정 (.env 입력 - 딱 3가지)
프로젝트 폴더의 `.env.example` 파일을 복사하여 이름을 `.env`로 바꾼 뒤, 아래 3개 항목만 본인 정보로 채워 넣습니다:

```ini
ZOTERO_USER_ID=1234567                   # https://www.zotero.org/settings/keys 에 적힌 숫자 ID
ZOTERO_API_KEY=본인의_API_키              # 동일 페이지에서 [Create new private key]로 생성
OBSIDIAN_VAULT_PATH=C:\Users\이름\Vault  # 내 Obsidian 볼트 폴더의 절대 경로
```

### 3단계: 프로그램 실행
- **윈도우**: **`run.bat`** 파일을 더블클릭합니다.
- **또는 터미널**:
  ```bash
  python main.py
  ```

---

## 화면 사용법

![예시 문헌으로 구성한 인용 그래프](assets/workspace.png)

1. **Library**에서 Zotero 컬렉션을 선택합니다. **Ctrl+F**로 폴더를 찾고 **Esc**로 검색을 지울 수 있습니다. 상단의 선택 범위를 확인하세요. **Entire library**를 체크하면 전체 라이브러리를 처리합니다.
2. 옵시디언 노트가 필요하면 **Create Obsidian notes**를 켜고 **Build network**를 누릅니다. **Activity**에서 작업 기록을 확인하고 필요할 때 접을 수 있습니다.
3. **Graph**에서 휠로 확대·축소하고 빈 공간을 끌어 이동합니다. 노드를 드래그해 배치를 바꾸거나 **Style**에서 크기와 색상을 조절하세요. 이름이 겹치면 일부를 숨기며 선택한 논문과 검색 결과를 우선 표시합니다.
4. **Citation index**를 켜고 논문을 선택합니다. **Cites**는 참고한 문헌, **Cited By**는 이 문헌을 인용한 논문입니다. 항목을 클릭해 그래프에서 이동하거나 **Open in Zotero**로 원본을 확인하세요.

---

## Obsidian(옵시디언)에서 결과 확인하기

빌드가 완료되면 옵시디언 볼트 내에 선택한 컬렉션 이름의 폴더로 노트들이 자동 생성됩니다.

1. **Obsidian**을 실행합니다.
2. `Ctrl + G` (Mac은 `Cmd + G`)를 눌러 **Graph View**를 엽니다.
3. 우측 상단 그래프 필터에 `path:"[선택한 폴더 이름]"`을 입력합니다.
4. 그래프 설정의 **Display** 항목에서 **Arrows(화살표)**를 켜면 인용 방향(`A ──> B`: A가 B를 인용함)을 화살표로 한눈에 볼 수 있습니다.
5. 각 논문 노트 내부의 `[Open in Zotero]` 링크를 누르면 조테로 원본 항목으로 즉시 점프합니다.

---

## 유용한 팁 & 자주 묻는 질문 (FAQ)

- **Obsidian(옵시디언)을 안 쓰는데 사용 가능한가요?** 네, 전혀 문제 없습니다! GUI 화면에서 **`Create Obsidian notes`** 체크를 해제(또는 CLI에서 `python main.py --cli --no-obsidian`)하면 마크다운 노트를 생성하지 않고 오직 데스크톱 GUI에서 인터랙티브 2D 인용 그래프 및 논문 탐색기만 단독으로 즐기실 수 있습니다.
- **논문에 DOI가 꼭 필요한가요?** 네, OpenAlex는 DOI를 기반으로 인용 데이터를 찾습니다. Zotero에서 논문에 DOI를 많이 채워둘수록 더 풍성한 인용망이 연결됩니다.
- **같은 폴더에 다시 실행해도 안전한가요?** 네! 다시 실행해도 인용 관계만 최신으로 갱신되며, 자동 생성 영역 아래에 사용자가 직접 적은 메모나 코멘트는 삭제되지 않고 그대로 보존됩니다.
- **내 개인정보는 안전한가요?** `.env` 파일에 저장된 API 키는 오직 내 컴퓨터에서만 작동하며 외부나 GitHub에 절대 공유되지 않습니다.
- **터미널 콘솔 모드로 쓰고 싶다면?** 터미널에서 `python main.py --cli`를 실행하면 콘솔 대화형으로 사용할 수 있습니다.

---

## 라이선스

MIT License. 학술 연구 및 개인 연구 목적으로 자유롭게 사용하실 수 있습니다.
