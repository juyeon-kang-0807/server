# 🎙️ Google STT + OpenAI GPT 규제 분석 통합 모듈
import os
import queue
import time
import threading
import pyaudio
import asyncio
from google.cloud import speech_v1p1beta1 as speech
from openai import OpenAI
import json

rules_path = os.path.join(os.path.dirname(__file__), "rules.json")
if not os.path.exists(rules_path):
    raise FileNotFoundError(f"⚠️ rules.json 파일을 찾을 수 없습니다: {rules_path}")

with open(rules_path, "r", encoding="utf-8") as f:
    RULES = json.load(f)

# -----------------------------
# 1️⃣ API & 인증 설정
# -----------------------------
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = r"C:\workspace\main_project1\stt\main-project1-475305-09901975d685.json"

cred_path = os.environ["GOOGLE_APPLICATION_CREDENTIALS"]
if not os.path.exists(cred_path):
    raise FileNotFoundError(f"❌ 인증 파일을 찾을 수 없습니다: {cred_path}")

OPENAI_API_KEY = "OPENAI_API_KEY"
openai_client = OpenAI(api_key=OPENAI_API_KEY)
print(f"✅ 인증 파일 확인됨: {cred_path}")

# -----------------------------
# 2️⃣ 마이크 설정
# -----------------------------
p = pyaudio.PyAudio()
device_index = None
for i in range(p.get_device_count()):
    info = p.get_device_info_by_index(i)
    if "mic" in info["name"].lower() or "microphone" in info["name"].lower():
        device_index = i
        break
if device_index is None:
    device_index = 0  # 기본 입력 장치

device_info = p.get_device_info_by_index(device_index)
rate = int(device_info.get("defaultSampleRate", 16000))
print(f"🎤 장치: {device_info['name']} / 샘플레이트: {rate}Hz")

# -----------------------------
# 3️⃣ 오디오 스트림
# -----------------------------
CHUNK = int(rate / 10)
audio_q = queue.Queue()

def callback(in_data, frame_count, time_info, status):
    audio_q.put(in_data)
    return (None, pyaudio.paContinue)

def start_stream():
    stream = p.open(
        format=pyaudio.paInt16,
        channels=1,
        rate=rate,
        input=True,
        input_device_index=device_index,
        frames_per_buffer=CHUNK,
        stream_callback=callback,
    )
    print("🎧 상담이 시작됩니다.")
    return stream

# -----------------------------
# 4️⃣ Google STT 설정
# -----------------------------
def get_client():
    return speech.SpeechClient()

def get_config():
    config = speech.RecognitionConfig(
        encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
        sample_rate_hertz=rate,
        language_code="ko-KR",
        enable_automatic_punctuation=True,
        model="default"
    )
    return speech.StreamingRecognitionConfig(config=config, interim_results=True)

# -----------------------------
# 5️⃣ 오디오 제너레이터
# -----------------------------
def audio_generator():
    while True:
        chunk = audio_q.get()
        if chunk is None:
            break
        yield speech.StreamingRecognizeRequest(audio_content=chunk)
        time.sleep(0.05)

# -----------------------------
# 6️⃣ GPT 분석
# -----------------------------
LAW_GUIDE = "\n".join([f"- {r['law']} {r['article']} ({r['level']}): {r['text']}" for r in RULES])

def analyze_text_gpt(text: str):
    try:
        prompt = f"""
        
        너는 금융 상담 대화 분석 전문가다.
        다음 문장을 보고 누가 말했는지(speaker)와 규제 수준(level)을 JSON 형식으로만 출력해.
        ❌ 주의: 절대 코드블록을 붙이지 말고, 순수 JSON만 출력.


        [화자 분류 기준 — 매우 중요]
        1. 은행원(BANKER) 특징
        - **주도권**을 가진 화자. 상담을 시작하고 안내·질문·권유를 수행함.
        - “고객님”, “도와드리겠습니다”, “확인해보겠습니다”, “가입하시겠어요?”, “설명드릴게요” 등의 표현 사용.
        - 존댓말, 안내형 어미 (“-시겠어요”, “-드릴게요”, “-하실 수 있습니다”)가 많음.
        - 제품·이율·조건 등 **금융상품 설명 내용**을 포함하는 경우가 많음.
        - 규제 준수를 위해 “위험 고지”, “동의 확인”, “투자 성향 안내” 등의 문구를 사용함.
        - 종종 “잠시만요”, “시스템 확인 후 말씀드리겠습니다”와 같이 프로세스 안내가 들어감.

        2. 고객(CUSTOMER) 특징
        - **요구·질문 중심**의 화자.
        - “금리가 어떻게 돼요?”, “수수료 있나요?”, “그럼 손해보는 거 아니에요?” 등 직접적 질문 많음.
        - 반말 또는 반존대 (“~요?” “~인가요?”) 형태.
        - 때로는 단답형 응답 (“네”, “음”, “아니요”, “괜찮아요”) 포함.
        - 상담 도중 주제 변경 가능 (예: “아, 그리고 대출도 알아봐주세요.”)
        - 고객은 보통 대화 흐름상 **응답자** 역할이지만, 중간에 주도권을 가져가는 경우도 있음.

        3. 화자 구분 힌트
        - 상담 시작 문장은 거의 항상 **BANKER**가 시작.
        - “도와드릴까요?”, “어떤 업무 보시나요?” → BANKER
        - “적금 알아보려고요”, “금리 좀 알려주세요” → CUSTOMER
        - “~드릴게요” “~고객님” → BANKER / “~돼요?” → CUSTOMER
        - “잠시만요” 단독 발화는 BANKER일 확률 높음.

        당신은 아래의 절차를 순서대로 수행해야 합니다:
        1. 문장 세분화
        - 긴 STT 문장을 자연스러운 대화 단위(의미 단락)로 분리하세요.
        - 조사 반복이나 음성인식 오류(‘음’, ‘아’, ‘저기요’) 제거.
        - 문장 단위 끝에 마침표(`.`)를 붙여 발화 완결성을 유지.

        2. 화자 분리 (Speaker Identification)
        - 문체, 어조, 단어 선택, 상담 흐름 등을 기준으로 각 문장을 `BANKER` 또는 `CUSTOMER`로 분류.
        - 화자가 명확하지 않은 경우, 직전 문맥(질문 :양방향_화살표: 답변 관계)을 활용해 유추.
        - 은행원이 안내나 제안을 하는 경우 → BANKER
        - 고객이 질문이나 응답을 하는 경우 → CUSTOMER

        3. 발화 보정
        - STT 오류로 잘린 문장은 보정해 문법적으로 자연스럽게 만듭니다.
        - 불필요한 반복(“네네네”, “아 아 아”) 제거.
        - 의미가 명확하지 않은 부분은 생략하지 말고 “[불명확한 구간]”으로 표기.

        법적 기준:
        {LAW_GUIDE}
        
        세부 기준:
        - 심각
        1. 납입금액 오안내
        2. 수익률 단정적 판단
        3. 중도해지 불이익 미고지
        4. 고객에게 직접적인 금전적 손실이나 잘못된 의사결정을 유발할 수 있는 위반
        5. 반드시 즉시 정정해야 하는 사항
        6. 비속어 사용
    - 경고
        1. 시간압박성 권유(당장, 즉시)
        2. 부당권유에 해당하지만 즉각적인 금전 손실은 없는 경우
        3. 개선이 필요하지만 정보 자체는 틀리지 않음
        4. 현재는 사용 안 됨
        5. 용어 선택, 강압적 말투 등 경미한 개선 사항

        
        [답변 형식]
        1. level: 심각 / 경고 / 정상
        ==> 정상일 경우에는 아무것도 출력 안 함
        2. title: 한 줄 오류 요약 (예: "상품 정보 오안내", "시간 압박성 권유")
        3. description: 무엇이 잘못되었는지 간단히 설명
        4. suggestion: 상담원이 고객에게 어떻게 수정해서 말해야 하는지 (직접 대화체로)
        5. reference: 관련된 법령 또는 규정 (예: "금융소비자보호법 제19조")

        [출력 JSON]
        {{
        "speaker": "agent" | "customer",
        "text": "{text}",
        "level": "심각" | "경고" | "정상",
        "title": "",
        "description": "",
        "suggestion": "",
        "reference": ""
        }}
        """
        completion = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "너는 금융 상담 규제 준수 전문가야."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.4,
        )

        reply = completion.choices[0].message.content.strip()
        reply = reply.replace("```json", "").replace("```", "").strip()

        try:
            parsed = json.loads(reply)
        except json.JSONDecodeError:
            print("⚠️ JSON 파싱 실패, 휴리스틱 사용:", reply)
            parsed = {"speaker": "agent", "text": text, "level": "정상"}

        return parsed

    except Exception as e:
        return {"speaker": "agent", "text": text, "level": "정상", "error": str(e)}

# -----------------------------
# 7️⃣ STT 결과 처리
# -----------------------------
# -----------------------------
# 7️⃣ STT 결과 처리 (DB 저장 연결)
# -----------------------------
def process_results(responses):
    from server.care.crud import create_factcheck
    from server.care.schemas import FactCheckCreate
    from datetime import datetime

    for response in responses:
        if not response.results:
            continue

        result = response.results[0]
        transcript = result.alternatives[0].transcript.strip()

        if not result.is_final:
            print(f"\r💬 {transcript}", end="", flush=True)
            continue

        print(f"\n✅ 최종 문장: {transcript}")
        gpt_result = analyze_text_gpt(transcript)
        print(f"분석 결과: {gpt_result}")

        # ✅ GPT가 유효한 위반 내용일 때만 Supabase 저장
        try:
            if isinstance(gpt_result, dict) and gpt_result.get("level") in ["심각", "경고"]:
                data = FactCheckCreate(
                    consultation_no=48,  # 현재 상담 세션 번호
                    type="high" if gpt_result["level"] == "심각" else "medium",
                    category=gpt_result.get("title", "일반"),
                    description=gpt_result.get("description", transcript),
                    regulation=gpt_result.get("reference", ""),
                    suggestion=gpt_result.get("suggestion", ""),
                    original_text=transcript,
                    timestamp=datetime.now().isoformat(),   # ✅ 여기를 문자열로 변환
                )
                create_factcheck(data)
                print(f"✅ DB 저장 완료: {gpt_result['level']} / {gpt_result.get('title', '')}")
        except Exception as e:
            print(f"❌ DB 저장 실패: {e}")

        # ✅ WebSocket 전송 (프론트 반영용)
        try:
            from server.care.main import broadcast_json
            payload = {
                "speaker": gpt_result.get("speaker", "agent"),
                "text": transcript,
                "analysis": gpt_result,
                "ts": time.time(),
            }
            asyncio.run(broadcast_json(payload))
        except Exception as e:
            print("⚠️ WebSocket 전송 실패:", e)

# -----------------------------
# 8️⃣ 주기적 스트림 재시작
# -----------------------------
def restart_stream_every(seconds, stop_event):
    while not stop_event.is_set():
        time.sleep(seconds)
        audio_q.put(None)

# -----------------------------
# 9️⃣ 메인 실행
# -----------------------------
def run_stt_nlp():
    from server.care import main  # stop_flag 접근을 위해 import
    print("🎙️상담이 시작됩니다. 실시간 인식 중...")

    client = get_client()
    config = get_config()
    stop_event = threading.Event()
    threading.Thread(target=restart_stream_every, args=(7, stop_event), daemon=True).start()

    while not main.stop_flag:  # ✅ stop_flag 확인
        stream = start_stream()
        requests = audio_generator()
        responses = client.streaming_recognize(config, requests)
        try:
            process_results(responses)
        except Exception as e:
            print(f"\n⚠️ 오류 발생: {e}")
        finally:
            audio_q.queue.clear()
            stream.stop_stream()
            stream.close()

    print("🛑 STT 중지 신호 감지됨 — 종료 완료")


if __name__ == "__main__":
    run_stt_nlp()
