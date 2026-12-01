# 터미널에서 Solar 와 멀티턴 대화를 이어 가는 파일입니다. "종료"를 입력하면 끝납니다.
import os

import requests
from dotenv import load_dotenv

load_dotenv(".env", override=True)  # .env 에서 키를 읽습니다
API_KEY = os.getenv("UPSTAGE_API_KEY")
if not API_KEY:
    raise SystemExit(".env 파일에 UPSTAGE_API_KEY=키 한 줄을 적고 저장한 뒤 다시 실행합니다.")

URL = "https://api.upstage.ai/v1/chat/completions"
headers = {"Authorization": "Bearer " + API_KEY}


def chat(messages, model="solar-mini-4", **settings):
    # messages 를 보내고 응답 JSON 전체(result)를 돌려줍니다
    body = {"model": model, "messages": messages, **settings}
    response = requests.post(URL, headers=headers, json=body)
    response.raise_for_status()
    result = response.json()
    return result


system = {"role": "system", "content": "너는 IT 회사의 면접관이다. 지원자의 첫 메시지를 들으면 면접을 시작하는 질문을 하나 한다. 이후 지원자의 대답마다 꼬리 질문을 하나만 한다."}
messages = [system]  # 대화가 이 리스트에 쌓입니다
turn_count = 0

while True:
    try:
        text = input("나: ").strip()
    except (KeyboardInterrupt, EOFError):  # Ctrl+C 나 입력 끝이면 대화를 마칩니다
        break
    if text == "종료":
        break
    if not text:
        continue  # 빈 줄이면 다시 입력받습니다
    messages.append({"role": "user", "content": text})  # 이번 말을 붙입니다
    try:
        result = chat(messages)  # 쌓인 messages 전체를 보냅니다
    except requests.RequestException as error:
        print("호출하지 못했습니다:", error)
        print("401 이면 API 키를 확인합니다. 403 이면 크레딧을 확인합니다.")
        break
    answer = result["choices"][0]["message"]["content"]
    messages.append({"role": "assistant", "content": answer})  # 모델의 답도 붙입니다
    turn_count += 1
    print("면접관:", answer)
    print(f"[{turn_count}턴] 입력 토큰 {result['usage']['prompt_tokens']}개")

print(f"대화를 마칩니다. 모두 {turn_count}턴이었습니다.")
