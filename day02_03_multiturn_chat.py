# 터미널에서 Solar 와 멀티턴 대화를 이어 가는 파일입니다. "종료"를 입력하면 끝납니다.
import os

import requests
from dotenv import load_dotenv

# [준비] .env 에서 API 키를 읽고, 요청을 보낼 주소와 헤더를 정합니다
load_dotenv(".env", override=True)
API_KEY = os.getenv("UPSTAGE_API_KEY")
if not API_KEY:
    raise SystemExit(".env 파일에 UPSTAGE_API_KEY=키 한 줄을 적고 저장한 뒤 다시 실행합니다.")

URL = "https://api.upstage.ai/v1/chat/completions"
headers = {"Authorization": "Bearer " + API_KEY}


# [호출 함수] messages 를 Solar 에 보내고 응답을 받습니다
def chat(messages, model="solar-mini-4", **settings):
    """messages 를 보내고 응답 JSON 전체(result)를 돌려줍니다. settings 에는 temperature 같은 파라미터를 넣습니다."""
    body = {"model": model, "messages": messages, **settings}  # **settings 로 받은 추가 설정도 함께 넣습니다
    response = requests.post(URL, headers=headers, json=body)
    response.raise_for_status()
    result = response.json()
    return result


# [대화 기록] 면접관 설정(system)으로 대화를 시작합니다. 대화는 이 리스트에 쌓입니다
system = {"role": "system", "content": "너는 IT 회사의 면접관이다. 지원자의 첫 메시지를 들으면 면접을 시작하는 질문을 하나 한다. 이후 지원자의 대답마다 꼬리 질문을 하나만 한다."}
messages = [system]


# [한 턴] 노트북 02 G 에서 만든 함수와 같습니다
def chat_turn(text):
    """내 말(text)을 messages 에 붙여 보내고, 모델의 답도 messages 에 붙여 출력합니다."""
    # 1. 내 말(text)을 user 메시지로 messages 에 붙입니다
    messages.append({"role": "user", "content": text})
    # 2. 쌓인 messages 전체를 chat 으로 보내고, 응답을 result 에 담습니다
    result = chat(messages)
    # 3. result 에서 모델의 답을 꺼내 answer 에 담습니다
    answer = result["choices"][0]["message"]["content"]
    # 4. 모델의 답(answer)을 assistant 메시지로 messages 에 붙입니다
    messages.append({"role": "assistant", "content": answer})
    print("모델:", answer)


# [대화 반복] "종료"를 입력할 때까지 내 말을 입력받고 한 턴씩 대화합니다
turn_count = 0
while True:
    # 입력: 터미널에서 내 말을 한 줄 받습니다(앞뒤 빈칸은 지웁니다)
    text = input("나: ").strip()

    # 종료: "종료"를 입력하면 반복을 끝내고, 빈 줄을 입력하면 다시 입력받습니다
    if text == "종료":
        break
    if not text:
        continue

    # 대화: 한 턴을 주고받고, 쌓인 messages 개수를 보여 줍니다
    chat_turn(text)
    turn_count += 1
    print(f"[{turn_count}턴] messages 개수 {len(messages)}개")

# [마무리] 모두 몇 턴이었는지 알려 줍니다
print(f"대화를 마칩니다. 모두 {turn_count}턴이었습니다.")
