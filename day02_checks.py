"""2일차 노트북의 준비 셀과 확인 셀이 부르는 검사 코드입니다.

배우는 코드가 아니므로 읽거나 고치지 않아도 됩니다. 노트북의 셀은 이 파일의 함수를 한 줄로 부릅니다.
- 이 파일을 불러오면(import) 그 뒤로 셀에서 생긴 문제를 영어 오류 화면 대신 한글 안내로 보여 줍니다.
- API 키 값은 어디에도 출력하지 않습니다. 컴퓨터의 폴더 경로도 출력하지 않습니다.
- 파이썬 3.12 가 아닌 커널에서도 한글 안내가 나오도록 오래된 파이썬에서도 되는 문법만 씁니다.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

URL = "https://api.upstage.ai/v1/chat/completions"
KEY_NAME = "UPSTAGE_API_KEY"
KEYS_PAGE = "https://console.upstage.ai/api-keys"
GUIDE_EXAMPLE_KEY = "여기에-복사한-키"  # 가이드 문서 "Upstage API 키 발급과 .env" 04절의 예시 글자

# "다시"가 나왔을 때 돌아갈 가이드 문서(제목과 절)
DOC_KEY = '가이드 문서 "Upstage API 키 발급과 .env"'
DOC_STARTER = '가이드 문서 "스타터 저장소 받기"'
DOC_SUBMIT = '가이드 문서 "과제 제출하기"'

PASS = "통과"
AGAIN = "다시"
NOT_YET = "아직"

# 준비 셀이 통과했는지 기억해 두고, 뒤 셀에서 문제가 생기면 준비 셀부터 보라고 알려 줍니다.
STATE = {"setup_ok": False}
SETUP_NAMES = ("os", "requests", "load_dotenv", "check_setup", "chat", "URL", "API_KEY", "headers")


class Stop(Exception):
    """한글 안내만 보여 주고 셀을 멈출 때 씁니다(영어 오류 화면 없음)."""


# ---------------------------------------------------------------- 준비 셀


def check_setup():
    """준비 셀: .env 와 키를 확인하고, Solar 에 아주 짧은 요청을 한 번 보내 답이 오는지 봅니다."""
    STATE["setup_ok"] = False
    folder = Path.cwd()
    env_file = folder / ".env"
    if not (folder / "pyproject.toml").is_file():
        raise Stop(_again("노트북이 스타터 저장소 폴더 밖에서 실행되고 있습니다.",
                          "VS Code 에서 sesac-day02 폴더를 열고(%s의 05절) 그 안의 노트북을 다시 엽니다." % DOC_STARTER))
    example_problem = _example_has_key(folder)
    if example_problem:
        raise Stop(example_problem)
    if not env_file.is_file():
        similar = _lookalike(folder)
        todo = ("README.md 와 같은 자리에 .env 파일을 만들고 %s= 뒤에 키를 붙여 넣어 저장한 뒤 이 셀을 다시 실행합니다(%s의 04절)."
                % (KEY_NAME, DOC_KEY))
        if similar:
            todo = ("새 파일을 만들지 않고, VS Code 탐색기에서 그 파일의 이름을 .env 로 바꿉니다(이름 바꾸기). 키가 든 파일이 둘이 되면 다른 하나가 GitHub 에 올라갈 수 있습니다. "
                    "그다음 이 셀을 다시 실행합니다(%s의 08절)." % DOC_KEY)
        raise Stop(_again(".env 파일을 찾지 못했습니다." + similar, todo))
    key = os.environ.get(KEY_NAME)
    if key is None or KEY_NAME not in _env_names(env_file):
        raise Stop(_again(".env 에 %s= 로 시작하는 줄이 없습니다." % KEY_NAME,
                          "이름을 .env.example 에 적힌 %s 와 글자 하나까지 똑같이 적고 저장한 뒤 이 셀을 다시 실행합니다(%s의 04절)."
                          % (KEY_NAME, DOC_KEY)))
    problem = _key_problem(key)
    if problem:
        raise Stop(problem)
    _test_call(key)
    STATE["setup_ok"] = True
    STATE["had_problem"] = False
    print("통과: .env 에서 키를 찾았고 Solar 가 답했습니다(모델 호출 1회). 아래 셀로 넘어갑니다.")


def _key_problem(key):
    if key.strip() == "":
        return _again("%s= 뒤가 비어 있습니다." % KEY_NAME,
                      "= 뒤에 키를 붙여 넣고 저장합니다. 탭의 파일 이름 옆에 동그라미가 있으면 아직 저장하지 않은 것입니다(Windows Ctrl+S, macOS Command+S). 그다음 이 셀을 다시 실행합니다.")
    if GUIDE_EXAMPLE_KEY in key:
        return _again("가이드 문서의 예시 글자(%s)가 그대로 있습니다." % GUIDE_EXAMPLE_KEY,
                      "예시 글자를 지우고 Upstage Console 에서 복사한 키를 붙여 넣어 저장한 뒤 이 셀을 다시 실행합니다.")
    if any(ch in key for ch in "\u201c\u201d\u2018\u2019"):
        return _again("키 앞뒤에 둥근 따옴표(\u201c \u201d)가 들어 있습니다.",
                      "= 뒤에는 따옴표 없이 키만 남기고 저장한 뒤 이 셀을 다시 실행합니다.")
    if any(ord(ch) > 127 for ch in key):
        return _again("키에 한글이나 다른 글자가 섞여 있습니다.",
                      "= 뒤에는 복사한 키만 남기고 저장한 뒤 이 셀을 다시 실행합니다.")
    if any(ch.isspace() for ch in key):
        return _again("키 가운데에 빈칸이 있습니다.",
                      "키를 다시 복사해 한 번에 붙여 넣고 저장한 뒤 이 셀을 다시 실행합니다.")
    return None


def _test_call(key):
    import requests
    body = {"model": "solar-mini-4", "messages": [{"role": "user", "content": "안녕"}], "max_tokens": 1}
    try:
        response = requests.post(URL, headers={"Authorization": "Bearer " + key}, json=body, timeout=30)
    except requests.exceptions.Timeout:
        raise Stop(_network_text(timeout=True))
    except requests.exceptions.ConnectionError:
        raise Stop(_network_text())
    if response.status_code != 200:
        raise Stop(_http_text(response.status_code, _json_or_none(response)))


def _example_has_key(folder):
    example = folder / ".env.example"
    if not example.is_file():
        return None
    for name, value in _env_pairs(example):
        if name == KEY_NAME and value and GUIDE_EXAMPLE_KEY not in value:
            return _again(".env.example 에 키가 적혀 있습니다. .env.example 은 GitHub 에 함께 올라가는 예시 파일입니다.",
                          ".env.example 의 키를 지워 %s= 만 남기고, 키는 새로 만든 .env 에 적습니다(%s의 08절). 이미 push 했다면 그 키는 폐기하고 새로 발급합니다(07절)."
                          % (KEY_NAME, DOC_KEY))
    return None


def _lookalike(folder):
    names = [p.name for p in folder.iterdir() if p.is_file()]
    similar = [n for n in names if n != ".env" and n != ".env.example"
               and (n.lower().startswith(".env") or n.lower() in ("env", "env.txt", "_env"))]
    if similar:
        return " 대신 %s 파일이 있습니다. 이름을 정확히 .env 로 바꿉니다." % ", ".join(sorted(similar))
    return ""


def _env_pairs(path):
    pairs = []
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return pairs
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        name = name.strip()
        if name.startswith("export "):
            name = name[len("export "):].strip()
        pairs.append((name, value.strip().strip("'\"")))
    return pairs


def _env_names(path):
    return [name for name, _ in _env_pairs(path)]


# ---------------------------------------------------------------- 한글 안내 문구


def _again(what, todo):
    return "다시: %s\n할 일: %s" % (what, todo)


def _network_text(timeout=False):
    what = "Upstage 의 응답이 너무 늦습니다." if timeout else "Upstage 에 연결하지 못했습니다."
    return _again(what, "인터넷(강의실 와이파이)에 연결돼 있는지, 브라우저에서 다른 사이트가 열리는지 확인한 뒤 이 셀을 다시 실행합니다. 계속되면 강사나 현장조교에게 이 화면을 보여 줍니다.")


def _http_text(status, body):
    error = body.get("error", {}) if isinstance(body, dict) else {}
    if not isinstance(error, dict):
        error = {}
    code = str(error.get("code", ""))
    message = str(error.get("message", ""))
    param = str(error.get("param", ""))
    if status == 401 and code == "api_key_is_blocked":
        return _again("Upstage 가 이 계정을 막았습니다(401).", "키를 새로 만들어도 풀리지 않습니다. 강사에게 이 화면을 보여 줍니다.")
    if status == 401:
        return _again("키가 맞지 않습니다(401). 키의 일부만 복사했거나, 다른 글자가 섞였거나, 이미 폐기한 키일 수 있습니다.",
                      "API 키 관리 페이지(%s)에서 키를 다시 복사하거나 새로 발급해 .env 의 = 뒤에 붙여 넣고 저장한 뒤, 맨 위 준비 셀을 다시 실행합니다(%s의 04절과 08절)."
                      % (KEYS_PAGE, DOC_KEY))
    if status == 403 and ("credit" in message.lower() or code == "api_key_is_not_allowed"):
        return _again("키는 맞지만 계정에 크레딧이 없어 Upstage 가 호출을 막았습니다(403).",
                      "결제 수단을 등록하지 말고 강사에게 이 화면을 보여 줍니다. 크레딧이 들어오면 같은 키로 맨 위 준비 셀을 다시 실행하면 됩니다.")
    if status == 403:
        return _again("Upstage 가 이 요청을 막았습니다(403).", "강사에게 이 화면을 보여 줍니다.")
    if status == 429 and code == "usage_limit_exceeded":
        return _again("계정의 한 달 사용 한도에 닿았습니다(429).", "강사에게 이 화면을 보여 줍니다.")
    if status == 429:
        return _again("1분 동안 보낼 수 있는 호출 수를 넘었습니다(429).", "1분쯤 기다린 뒤 이 셀을 다시 실행합니다.")
    if status == 400 and "deprecated" in message.lower():
        return _again("지금은 쓸 수 없는 옛 모델 이름입니다(400).", 'model 의 따옴표 안을 "solar-mini-4" 나 "solar-pro-4" 로 바꾸고 다시 실행합니다.')
    if status == 400 and param == "temperature":
        return _again("temperature 값이 받을 수 있는 범위를 벗어났습니다(400).", "temperature 는 0 부터 2 까지 넣을 수 있습니다. 값을 고쳐 다시 실행합니다.")
    if status == 400 and param:
        return _again("설정 값 %s 가 받을 수 있는 범위를 벗어났습니다(400)." % param, "바꾼 값을 처음 값으로 되돌리거나 고쳐 다시 실행합니다.")
    if status == 400:
        return _again("Upstage 가 요청 내용을 받지 않았습니다(400).", '모델 이름의 철자("solar-mini-4", "solar-pro-4")와 바꾼 값을 확인하고 다시 실행합니다.')
    if status == 404:
        return _again("요청을 보낸 주소(URL)가 틀렸습니다(404).", "URL 을 %s 로 되돌리고 다시 실행합니다." % URL)
    if status >= 500:
        return _again("Upstage 서버에 잠깐 문제가 있습니다(%d)." % status, "잠시 뒤 이 셀을 다시 실행합니다. 계속되면 강사에게 알립니다.")
    return _again("Upstage 가 오류를 돌려보냈습니다(상태 번호 %d)." % status, "이 화면을 강사나 현장조교에게 보여 줍니다.")


def _json_or_none(response):
    try:
        return response.json()
    except ValueError:
        return None


# ---------------------------------------------------------------- 셀의 오류를 한글로


def _explain(etype, value, tb, user_ns):
    if isinstance(value, Stop):
        return str(value)
    requests = sys.modules.get("requests")
    if requests is not None:
        if isinstance(value, requests.exceptions.Timeout):
            return _network_text(timeout=True)
        if isinstance(value, requests.exceptions.ConnectionError):
            return _network_text()
    if isinstance(value, ModuleNotFoundError):
        return _again("이 노트북에 필요한 패키지(%s)를 찾지 못했습니다. 커널이 이 폴더의 .venv 가 아닐 때 생깁니다." % (value.name or "?"),
                      "노트북 오른쪽 위의 커널을 .venv 가 들어간 항목으로 고릅니다(%s의 05절). 목록에 없으면 터미널에서 이 폴더로 와 uv sync 를 한 뒤 고르고, 맨 위 준비 셀부터 다시 실행합니다."
                      % DOC_STARTER)
    if isinstance(value, NameError):
        name = getattr(value, "name", None) or _quoted(str(value))
        todo = "이 셀보다 위의 셀을 위에서부터 차례로 실행한 뒤 이 셀을 다시 실행합니다. VS Code 를 다시 열었거나 커널을 다시 시작했다면 맨 위 준비 셀부터 실행합니다."
        if name in SETUP_NAMES:
            todo = "맨 위 준비 셀부터 위에서 차례로 실행한 뒤 이 셀을 다시 실행합니다."
        return _again("아직 만들지 않은 이름(%s)을 썼습니다." % name, todo)
    if isinstance(value, UnicodeDecodeError) and _env_unreadable():
        return _again(".env 파일을 읽을 수 없습니다. 파일의 글자 형식(UTF-16 등)이 VS Code 에서 만든 파일과 다릅니다. PowerShell 의 echo 로 만들면 이렇게 됩니다.",
                      ".env 를 지우고 VS Code 의 새 파일로 다시 만들어 %s= 뒤에 키를 붙여 넣고 저장한 뒤 이 셀을 다시 실행합니다(%s의 04절)."
                      % (KEY_NAME, DOC_KEY))
    if isinstance(value, UnicodeEncodeError):
        return _again("키에 한글이나 둥근 따옴표(\u201c \u201d)가 섞여 있습니다.",
                      ".env 의 = 뒤에 복사한 키만 남기고 저장한 뒤 맨 위 준비 셀을 다시 실행합니다.")
    found = _find_error_response(value, tb, user_ns)
    if found is not None:
        return _http_text(*found)
    if not STATE["setup_ok"]:
        return _again("맨 위 준비 셀이 아직 통과하지 않았습니다.",
                      "맨 위 준비 셀을 실행해 \"통과\"가 나오는지 봅니다. 준비 셀에서 이 안내가 나오면 이 화면을 강사나 현장조교에게 보여 줍니다.")
    if STATE.get("had_problem"):
        return _again("위쪽 셀이 끝까지 실행되지 않아 이 셀에 필요한 값이 비어 있습니다.",
                      "위에서 \"다시:\"가 나온 셀의 할 일을 따라 한 뒤, 그 셀부터 아래로 차례로 다시 실행합니다.")
    return _again("예상하지 못한 문제가 생겼습니다(문제 종류: %s)." % etype.__name__,
                  "바꾼 값이 있으면 처음 값으로 되돌려 다시 실행합니다. 그래도 같으면 이 화면을 강사나 현장조교에게 보여 줍니다.")


def _env_unreadable():
    path = Path.cwd() / ".env"
    try:
        path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return True
    except OSError:
        return False
    return False


def _quoted(text):
    found = re.search(r"'([^']+)'", text)
    return found.group(1) if found else "?"


def _find_error_response(value, tb, user_ns):
    """오류가 난 자리 근처에서 Upstage 의 오류 응답을 찾아 (상태 번호, 본문)을 돌려줍니다."""
    requests = sys.modules.get("requests")
    json_error = requests is not None and isinstance(value, getattr(requests.exceptions, "JSONDecodeError", ()))
    if not (isinstance(value, (KeyError, TypeError, IndexError)) or json_error):
        return None
    places = []
    while tb is not None:
        places.insert(0, tb.tb_frame.f_locals)
        tb = tb.tb_next
    places.append(user_ns or {})
    for place in places:
        for name in ("response", "result"):
            item = place.get(name)
            if requests is not None and isinstance(item, requests.Response) and item.status_code >= 400:
                return item.status_code, _json_or_none(item)
            if isinstance(item, dict) and "error" in item:
                return _status_from_error(item), item
        for item in list(place.values()):
            if isinstance(item, dict) and isinstance(item.get("error"), dict) and "message" in item["error"]:
                return _status_from_error(item), item
    return None


def _status_from_error(body):
    code = str(body.get("error", {}).get("code", ""))
    message = str(body.get("error", {}).get("message", "")).lower()
    if code in ("invalid_api_key", "api_key_is_blocked"):
        return 401
    if code == "api_key_is_not_allowed" or "credit" in message:
        return 403
    if code in ("too_many_requests", "usage_limit_exceeded"):
        return 429
    if code in ("internal_server_error", "unknown_error"):
        return 500
    return 400


def _handler(shell, etype, value, tb, tb_offset=None):
    try:
        print(_explain(etype, value, tb, getattr(shell, "user_ns", {})))
        STATE["had_problem"] = True
    except Exception:
        print("다시: 예상하지 못한 문제가 생겼습니다. 이 화면을 강사나 현장조교에게 보여 줍니다.")
    return []


def _install():
    try:
        from IPython import get_ipython
        shell = get_ipython()
    except ImportError:
        return
    if shell is not None:
        shell.set_custom_exc((Exception,), _handler)


_install()


# ---------------------------------------------------------------- 멀티턴 셀이 부르는 함수


def prepare_turn(turns, turn, text, first=1):
    """턴 셀이 부릅니다. 이번 턴을 보내도 되면 True, 아니면 안내를 보여 주고 False 를 돌려줍니다.

    - 칸이 비었거나 앞 턴을 건너뛰었으면 보내지 않습니다.
    - 앞 턴을 다시 했으면 그 뒤 턴의 대화를 지웁니다(대화가 겹쳐 쌓이지 않게).
    """
    if not str(text).strip():
        print(_again("%d턴에 보낼 말이 비어 있습니다." % turn, "따옴표 사이에 내 말을 적고 이 셀을 다시 실행합니다."))
        return False
    missing = [n for n in range(first, turn) if n not in turns]
    if missing:
        where = "시작 셀(0턴)" if missing[0] == 0 else "%d턴 셀" % missing[0]
        print("%s: %s을 먼저 실행합니다. 대화는 턴 번호 순서대로 이어집니다." % (NOT_YET, where))
        return False
    later = sorted(n for n in turns if n > turn)
    for n in later:
        del turns[n]
    if later:
        print("알림: %d턴을 다시 보내므로 그 뒤의 %s턴 대화를 지웠습니다. 다음 턴 셀도 다시 실행합니다."
              % (turn, ", ".join(str(n) for n in later)))
    elif turn in turns:
        print("알림: %d턴을 다시 보냅니다. %d턴 자리를 새 대화로 덮어씁니다." % (turn, turn))
    return True


# ---------------------------------------------------------------- 확인 셀


def check_my_question():
    """노트북 01 확인: 내가 정한 질문으로 ask 를 불러 답이 나오는지 봅니다(모델 호출 1회)."""
    names = _names()
    if "my_question" not in names:
        print("%s: 바로 위 적기 셀(my_question)을 먼저 실행합니다." % NOT_YET)
        return
    question = str(names["my_question"]).strip()
    if not question:
        print(_again("my_question 이 비어 있습니다.", "따옴표 사이에 내 질문을 적고 그 적기 셀을 다시 실행한 뒤 이 셀을 실행합니다."))
        return
    if "ask" not in names:
        print("%s: D4 묶음에서 함수 ask 를 만드는 셀을 먼저 실행합니다." % NOT_YET)
        return
    answer = names["ask"](question)
    if isinstance(answer, str) and answer.strip():
        print("%s: 내 질문으로 함수 ask 를 불러 답을 받았습니다.\n\n질문: %s\n답: %s" % (PASS, question, answer))
    else:
        print(_again("답이 비어 있습니다.", "질문을 조금 바꿔 다시 실행합니다. 계속 비어 있으면 강사에게 알립니다."))


def check_doc_notes():
    """노트북 02 F 확인: 공식 문서에서 찾아 적은 칸이 채워졌는지 봅니다."""
    labels = (("model_names", "모델 이름"), ("reasoning_values", "reasoning_effort 값"),
              ("my_parameter", "내가 고른 파라미터"), ("my_parameter_doc", "문서의 설명"))
    _show(_blank_rows(_names(), labels, "F 묶음의 적기 셀"))


def check_case():
    """노트북 03 C 확인: 환각 사례 기록 칸을 보고, README 에 붙여 넣을 글을 출력합니다."""
    labels = (("case_question", "질문"), ("case_answer", "모델의 답(틀린 부분)"),
              ("case_fact", "사실"), ("case_source", "확인한 출처"))
    names = _names()
    rows = _blank_rows(names, labels, "C 묶음의 적기 셀")
    _show(rows)
    if all(row["status"] == PASS for row in rows):
        print("\n아래 네 줄을 복사해 README 의 \"환각 사례 1건\" 아래에 붙여 넣습니다.\n")
        for name, label in labels:
            print("- %s: %s" % (label, _one_line(names[name])))


def check_company():
    """과제 B 확인: 회사 정보 칸."""
    _show([_text_row(_names(), "company", "회사 정보", "B 묶음의 적기 셀")])


def check_applicant():
    """과제 C 확인: 지원자 정보 칸. 실명과 연락처가 없는지도 봅니다."""
    _show([_text_row(_names(), "applicant", "지원자 정보", "C 묶음의 적기 셀", person=True)])


def check_turns():
    """과제 E 확인: 시작 셀(0턴)부터 5턴까지의 대화가 모두 있는지, 입력 토큰이 턴마다 늘었는지 봅니다."""
    names = _names()
    if "turns" not in names:
        print("%s: D 묶음의 \"대화 처음으로\" 셀과 턴 셀을 먼저 실행합니다." % NOT_YET)
        return
    turns = names["turns"]
    rows = []
    for n in range(0, 6):
        label = "시작 셀(0턴)" if n == 0 else "%d턴" % n
        if n not in turns:
            rows.append(_row(label, "없음", NOT_YET, "D 묶음의 %s을 실행합니다." % (label if n == 0 else label + " 셀")))
            continue
        reply = str(turns[n].get("interviewer") or "").strip()
        tokens = turns[n].get("usage", {}).get("prompt_tokens")
        if not reply:
            rows.append(_row(label, "면접관의 답이 비어 있음", AGAIN, "그 턴 셀을 다시 실행합니다."))
        else:
            rows.append(_row(label, "입력 토큰 %s" % tokens, PASS))
    counts = [turns[n]["usage"].get("prompt_tokens", 0) for n in sorted(turns)]
    if len(counts) == 6 and counts != sorted(counts):
        rows.append(_row("입력 토큰", "턴마다 늘지 않음", AGAIN, "\"대화 처음으로\" 셀부터 턴 셀을 차례로 다시 실행합니다."))
    _show(rows)


def check_temperature():
    """과제 F 확인: temperature 0 과 1 의 첫 면접 질문이 2개씩 있는지 봅니다."""
    names = _names()
    if "first_questions" not in names:
        print("%s: F 묶음의 실행 셀을 먼저 실행합니다." % NOT_YET)
        return
    found = names["first_questions"]
    rows = []
    for t in (0, 1):
        answers = [a for a in found.get(t, []) if str(a or "").strip()]
        if len(answers) >= 2:
            rows.append(_row("temperature %d" % t, "첫 질문 %d개" % len(answers), PASS))
        else:
            rows.append(_row("temperature %d" % t, "첫 질문 %d개" % len(answers), AGAIN, "F 묶음의 실행 셀을 다시 실행합니다."))
    _show(rows)


def check_submit():
    """과제 G 확인: .env 와 키가 내 저장소에 올라가지 않는지 봅니다."""
    _guard(lambda: _show(_submit_rows(), "다시가 한 줄이라도 있으면 push 하지 않습니다."))


def check_readme():
    """과제 H 확인: README 의 제출할 내용 네 칸과 제출 전 확인 표시를 봅니다."""
    _guard(lambda: _show(_readme_rows()))


# ---------------------------------------------------------------- 제출 확인(git)


def _submit_rows():
    if shutil.which("git") is None:
        return [_row("git", "찾지 못함", AGAIN, "git 이 설치돼 있어야 합니다. 1일차 가이드 문서 \"Git 설치 및 설정\"을 보고, VS Code 를 다시 연 뒤 이 셀을 실행합니다.")]
    inside = _git(["rev-parse", "--is-inside-work-tree"])
    if inside is None or inside[0] != 0 or inside[1].strip() != "true":
        return [_row("git 저장소", "아님", AGAIN, "이 폴더가 git 저장소가 아닙니다. %s의 02절과 03절대로 내 저장소를 받아 그 폴더에서 엽니다." % DOC_STARTER)]
    stop = "push 하지 않습니다. "
    upload = _upload_candidates()
    rows = []
    # 1. .gitignore 파일의 줄만 보고 판정합니다.
    if _gitignore_has_env():
        rows.append(_row(".gitignore 에 .env", "있음", PASS))
    else:
        rows.append(_row(".gitignore 에 .env", "없음", AGAIN,
                         ".gitignore 맨 아래 새 줄에 .env 한 줄을 적고 저장한 뒤 이 셀을 다시 실행합니다(%s의 05절)." % DOC_KEY))
    # 2. .env 와 비슷한 이름의 파일(.env.txt, env, .env copy 등)은 .gitignore 에 걸리지 않고 올라갑니다.
    similar = sorted(p for p in upload if _looks_like_env(p))
    if similar:
        rows.append(_row(".env 와 비슷한 이름", "있음: " + ", ".join(similar[:5]), AGAIN,
                         stop + "이 파일에도 키가 들어 있을 수 있습니다. 키는 .env 한 곳에만 두고 이 파일은 지운 뒤 이 셀을 다시 실행합니다. 이미 git add 나 commit 을 했으면 현장조교에게 이 화면을 보여 줍니다."))
    else:
        rows.append(_row(".env 와 비슷한 이름", "없음", PASS))
    # 3. 올릴 목록(git add 로 넣은 것)과 지난 commit 을 나눠 봅니다.
    in_head = _git(["ls-tree", "--name-only", "HEAD", "--", ".env"])
    in_head = in_head is not None and in_head[0] == 0 and in_head[1].strip() != ""
    staged = _git(["diff", "--cached", "--name-only"])
    staged = staged is not None and ".env" in staged[1].split("\n")
    untracked = _git(["ls-files", "-o", "--exclude-standard", "--", ".env"])
    untracked = untracked is not None and untracked[1].strip() != ""
    if in_head:
        rows.append(_row("올릴 목록에 .env", "지난 commit 에 들어 있음", AGAIN, stop + "아래 commit 기록 줄의 할 일을 따릅니다."))
    elif staged:
        rows.append(_row("올릴 목록에 .env", "들어 있음(git add 로 넣음)", AGAIN,
                         stop + "터미널에서 git rm --cached .env 를 입력해 올릴 목록에서 뺍니다. 내 컴퓨터의 .env 는 그대로 남습니다(%s의 06절)." % DOC_SUBMIT))
    elif untracked:
        rows.append(_row("올릴 목록에 .env", "git add . 를 하면 들어감", AGAIN,
                         "위 첫 줄대로 .gitignore 에 .env 를 넣은 뒤 이 셀을 다시 실행합니다."))
    else:
        rows.append(_row("올릴 목록에 .env", "없음", PASS))
    # 4. commit 기록: GitHub 에 올라간 것과 아직 올리지 않은 것(한 번 넣었다 뺀 commit 도)을 봅니다.
    pushed = _git(["log", "--remotes", "--oneline", "--", ".env"])
    pushed = pushed is not None and pushed[0] == 0 and pushed[1].strip() != ""
    local = _git(["log", "--branches", "--not", "--remotes", "--oneline", "--", ".env"])
    local = local[1].strip().splitlines() if local is not None and local[0] == 0 else []
    if pushed:
        rows.append(_row("commit 기록에 .env", "GitHub 에 올라간 commit 에 있음", AGAIN, _leaked_todo()))
    elif local:
        rows.append(_row("commit 기록에 .env", "아직 올리지 않은 commit %d개에 있음" % len(local), AGAIN,
                         stop + "이 화면을 현장조교에게 보여 주고 함께 commit 기록에서 뺍니다(%s의 06절)." % DOC_SUBMIT))
    else:
        rows.append(_row("commit 기록에 .env", "없음", PASS))
    # 5. .env 의 키 값이 올라갈 수 있는 파일(노트북 원문 포함)과 아직 올리지 않은 commit 에 들어 있는지 봅니다.
    rows.append(_key_row(upload, stop))
    status = _git(["status", "--porcelain", "--untracked-files=all"])
    changed = [line[3:].strip().strip('"') for line in (status[1].splitlines() if status is not None else [])]
    changed = [name for name in changed if name and name != ".env"]
    if changed:
        rows.append(_row("올라갈 파일", ", ".join(changed[:8]) + (" 외 %d개" % (len(changed) - 8) if len(changed) > 8 else ""), PASS))
    return rows


def _leaked_todo():
    return ("push 는 더 하지 않습니다. 올라간 키는 이미 노출된 것이라 먼저 %s의 07절대로 키를 폐기하고 새로 발급합니다. "
            "그다음 이 화면을 현장조교에게 보여 줍니다." % DOC_KEY)


def _key_row(upload, stop):
    env_file = Path.cwd() / ".env"
    key = ""
    if env_file.is_file():
        for name, value in _env_pairs(env_file):
            if name == KEY_NAME:
                key = value
    if len(key) < 8:
        return _row("키가 든 파일", "검사할 키 없음(.env 에 키가 없음)", PASS)
    needle = key.encode("utf-8")
    found = []
    for name in upload:
        path = Path.cwd() / name
        if name == ".env" or not path.is_file():
            continue
        try:
            if path.stat().st_size <= 20 * 1024 * 1024 and needle in path.read_bytes():
                found.append(name)
        except OSError:
            continue
    local = _grep_history(key, ["--branches", "--not", "--remotes"])
    pushed = _grep_history(key, ["--remotes"])
    if pushed:
        return _row("키가 든 파일", "GitHub 에 올라간 commit 의 파일에 있음: " + ", ".join(pushed[:5]), AGAIN, _leaked_todo())
    if found or local:
        names = sorted(set(found) | set(local))
        todo = stop + "그 파일에서 키를 지우고 저장합니다(키는 .env 에만 둡니다). 그다음 이 셀을 다시 실행합니다."
        if local:
            todo = stop + "아직 올리지 않은 commit 에 키가 남아 있습니다. 이 화면을 현장조교에게 보여 주고 함께 commit 기록에서 뺍니다(%s의 06절)." % DOC_SUBMIT
        return _row("키가 든 파일", "있음: " + ", ".join(names[:5]), AGAIN, todo)
    return _row("키가 든 파일", "없음", PASS)


def _grep_history(key, which):
    """commit 기록 속 파일에서 키를 찾아 파일 이름만 돌려줍니다. 키는 명령 줄에 넣지 않고 임시 파일로 넘깁니다."""
    revs = _git(["rev-list", "--max-count=200"] + which)
    revs = revs[1].split() if revs is not None and revs[0] == 0 else []
    if not revs:
        return []
    import tempfile
    handle, pattern = tempfile.mkstemp()
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(key + "\n")
        done = _git(["grep", "-l", "-F", "-f", pattern] + revs)
    finally:
        os.unlink(pattern)
    if done is None or done[0] != 0:
        return []
    names = set()
    for line in done[1].splitlines():
        name = line.split(":", 1)[1] if ":" in line else line
        if name != ".env":
            names.add(name)
    return sorted(names)


def _upload_candidates():
    """git add . 로 올라갈 수 있는 파일(이미 기록된 파일과 .gitignore 에 걸리지 않는 새 파일) 목록입니다."""
    done = _git(["ls-files", "-co", "--exclude-standard"])
    if done is None or done[0] != 0:
        return []
    return [line.strip().strip('"') for line in done[1].splitlines() if line.strip()]


def _looks_like_env(name):
    base = name.replace("\\", "/").split("/")[-1].lower()
    if base in (".env", ".env.example"):
        return False
    return (base.startswith(".env") or base.endswith(".env") or base in ("env", "_env", "dotenv")
            or re.match(r"^_?env[ ._(-]", base) is not None)


def _gitignore_has_env():
    path = Path.cwd() / ".gitignore"
    if not path.is_file():
        return False
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        if line.strip() in (".env", "/.env", ".env*", "*.env"):
            return True
    return False


def _git(args):
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        done = subprocess.run(["git", "-c", "core.quotepath=false"] + args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=20, creationflags=flags, cwd=str(Path.cwd()))
    except (OSError, subprocess.SubprocessError):
        return None
    return done.returncode, done.stdout.decode("utf-8", errors="replace")


# ---------------------------------------------------------------- README 확인

README_PARTS = ("환각 사례 1건", "주요 기능", "시스템 구조", "핵심 코드 원리")
README_GUIDE_LINES = (
    "`day02_03_hallucination.ipynb` 의 C 묶음 확인 셀이 출력한 네 줄을 붙여 넣습니다.",
    "내 면접 연습 챗봇이 하는 일을 2~3줄로 적습니다.",
    "면접관 역할과 회사 정보, 지원자 정보, 대화 기록이 각각 어디에 들어가 모델에 전달되는지 적습니다.",
    "챗봇이 앞의 대화를 기억하는 것처럼 보이는 이유를 과제 노트북의 코드에서 찾아 내 말로 적습니다.",
)
CASE_LABELS = ("질문", "모델의 답(틀린 부분)", "사실", "확인한 출처")


def _readme_rows():
    path = Path.cwd() / "README.md"
    if not path.is_file():
        return [_row("README.md", "찾지 못함", AGAIN, "스타터의 README.md 가 이 폴더에 있어야 합니다. 지웠다면 현장조교에게 알립니다.")]
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    sections = _sections(text, "### ")
    rows = []
    for part in README_PARTS:
        body = [line for line in sections.get(part, []) if line.strip() and line.strip() not in README_GUIDE_LINES]
        if part == "환각 사례 1건":
            empty = [label for label in CASE_LABELS
                     if not any(re.match(r"^\s*-\s*" + re.escape(label) + r"\s*:\s*\S", line) for line in body)]
            if part not in sections:
                rows.append(_row(part, "칸을 찾지 못함", AGAIN, "README 의 ### %s 제목을 지우지 않았는지 봅니다." % part))
            elif empty:
                rows.append(_row(part, "비어 있음: " + ", ".join(empty), AGAIN, "노트북 03 C 묶음 확인 셀이 출력한 네 줄을 붙여 넣고 README 를 저장합니다."))
            else:
                rows.append(_row(part, "적음", PASS))
            continue
        filled = [line for line in body if not line.startswith("#")]
        if part not in sections:
            rows.append(_row(part, "칸을 찾지 못함", AGAIN, "README 의 ### %s 제목을 지우지 않았는지 봅니다." % part))
        elif not filled:
            rows.append(_row(part, "비어 있음", AGAIN, "README 의 ### %s 아래에 적고 저장한 뒤 이 셀을 다시 실행합니다." % part))
        else:
            rows.append(_row(part, "적음", PASS))
    checks = _sections(text, "## ").get("제출 전 확인", [])
    boxes = [line for line in checks if re.match(r"^\s*- \[[ xX]\]", line)]
    done = [line for line in boxes if re.match(r"^\s*- \[[xX]\]", line)]
    if not boxes:
        rows.append(_row("제출 전 확인", "목록을 찾지 못함", AGAIN, "README 의 ## 제출 전 확인 목록을 지우지 않았는지 봅니다."))
    elif len(done) < len(boxes):
        rows.append(_row("제출 전 확인", "%d개 가운데 %d개 표시" % (len(boxes), len(done)), NOT_YET,
                         "마친 항목의 [ ] 를 [x] 로 바꾸고 README 를 저장한 뒤 이 셀을 다시 실행합니다."))
    else:
        rows.append(_row("제출 전 확인", "%d개 모두 표시" % len(boxes), PASS))
    return rows


def _sections(text, prefix):
    found = {}
    current = None
    for line in text.splitlines():
        if line.startswith(prefix):
            current = line[len(prefix):].strip()
            found[current] = []
        elif current is not None:
            if prefix == "### " and line.startswith("## "):
                current = None
                continue
            if prefix == "## " and line.startswith("## "):
                current = None
                continue
            found[current].append(line)
    return found


# ---------------------------------------------------------------- 보여 주기


def _names():
    """노트북의 변수들(적기 칸에 적은 값)을 읽습니다."""
    try:
        from IPython import get_ipython
        shell = get_ipython()
        if shell is not None:
            return shell.user_ns
    except ImportError:
        pass
    import inspect
    try:
        return dict(inspect.currentframe().f_back.f_back.f_globals)
    except Exception:
        return {}


def _blank_rows(names, labels, where):
    rows = []
    for name, label in labels:
        if name not in names:
            rows.append(_row(label, "적지 않음", NOT_YET, "%s을 먼저 실행합니다." % where))
        elif not _one_line(names[name]):
            rows.append(_row(label, "비어 있음", AGAIN, "따옴표 사이에 적고 그 적기 셀을 다시 실행한 뒤 이 셀을 실행합니다."))
        else:
            rows.append(_row(label, _one_line(names[name])[:40], PASS))
    return rows


EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"01[016789][-. ]?\d{3,4}[-. ]?\d{4}")


def _text_row(names, name, label, where, person=False):
    if name not in names:
        return _row(label, "적지 않음", NOT_YET, "%s을 먼저 실행합니다." % where)
    lines = [line for line in str(names[name]).splitlines() if line.strip()]
    if not lines:
        return _row(label, "비어 있음", AGAIN, "따옴표 사이에 3~5줄로 적고 그 적기 셀을 다시 실행합니다.")
    text = "\n".join(lines)
    if EMAIL.search(text) or PHONE.search(text):
        return _row(label, "연락처가 들어 있음", AGAIN, "이메일과 전화번호를 지우고 그 적기 셀을 다시 실행합니다. 공개 저장소에 올라갑니다.")
    if person and re.search(r"(^|\s)(이름|성명)\s*[:：]", text):
        return _row(label, "이름 칸이 있음", AGAIN, "실명은 넣지 않습니다. 이름 줄을 지우고 그 적기 셀을 다시 실행합니다.")
    if len(lines) < 3 or len(lines) > 5:
        return _row(label, "%d줄" % len(lines), AGAIN, "3~5줄로 맞춰 적고 그 적기 셀을 다시 실행합니다.")
    return _row(label, "%d줄" % len(lines), PASS)


def _row(item, value, status, todo=""):
    return {"item": item, "value": value, "status": status, "todo": todo}


def _closing(rows):
    statuses = [row["status"] for row in rows]
    if NOT_YET in statuses and AGAIN not in statuses:
        return "아직 실행하지 않은 셀이 있습니다. 할 일을 따라 한 뒤 이 셀을 다시 실행합니다."
    if AGAIN in statuses:
        return "다시가 나온 줄은 할 일을 따라 한 뒤 이 셀을 다시 실행합니다."
    return "모두 통과입니다."


def _show(rows, warning=""):
    """결과를 표로 보여 줍니다. 노트북에서는 표 모양으로, 그 밖에서는 줄 글로 나옵니다."""
    table = ["| 항목 | 읽은 값 | 결과 | 할 일 |", "|---|---|---|---|"]
    lines = []
    for row in rows:
        status = row["status"] if row["status"] == PASS else "**%s**" % row["status"]
        table.append("| %s | %s | %s | %s |" % (_md(row["item"]), _md(row["value"]), status, _md(row["todo"])))
        lines.append(("%s: %s [%s] %s" % (row["item"], row["value"], row["status"], row["todo"])).rstrip())
    closing = _closing(rows)
    if warning and any(row["status"] == AGAIN for row in rows):
        closing = closing + " " + warning
    try:
        from IPython import get_ipython
        from IPython.display import display
        shell = get_ipython()
    except ImportError:
        shell = None
    if shell is None:
        print("\n".join(lines + [closing]))
    else:
        display({"text/markdown": "\n".join(table + ["", closing]), "text/plain": "\n".join(lines + [closing])}, raw=True)


def _guard(job):
    try:
        job()
    except Exception as error:
        print("다시: 확인하는 중에 예상하지 못한 문제가 생겼습니다(문제 종류: %s). 이 화면을 현장조교에게 보여 줍니다." % type(error).__name__)


def _one_line(value):
    return " ".join(str(value).split())


def _md(text):
    """표 칸 안의 글자가 표 모양을 깨지 않게 기호 앞에 역슬래시를 붙입니다."""
    return re.sub(r"([\\\x60*_\[\]<>|#])", r"\\\1", str(text))
