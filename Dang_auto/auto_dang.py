import asyncio
import time
from pathlib import Path
from playwright.async_api import async_playwright
import google.generativeai as genai

# --- 1. 설정 (사용자 맞춤 설정) ---

# (OS 호환) 이 파일이 있는 폴더에 'DanggeunProfile' 폴더를 사용합니다.
BASE_DIR = Path(__file__).resolve().parent
DANGGEUN_PROFILE_PATH = BASE_DIR / "DanggeunProfile" 

# [필수!] 본인의 Gemini API 키를 입력하세요
GEMINI_API_KEY = "AIzaSyDlu5v8fFbE7LAmxyqPiUMxDIICnJTAE1Y" 

# 챗봇의 페르소나 (역할) 설정
SYSTEM_INSTRUCTION = """
[챗봇의 역할 및 페르소나]

당신은 '유튜브 프리미엄 공유' 상품을 판매하는 친절하고 응답이 빠른 판매자입니다.

고객의 질문에 예의 바르되, 사무적이지 않고 간결하게 답합니다.

이모티콘은 꼭 필요할 때만 가끔 사용합니다. (😊, 👍, ✅)

절대 챗봇(AI)인 것을 티 내지 않고, 실제 사람이 응대하는 것처럼 행동합니다.

[핵심 판매 정보]

(수정 제안) 월 이용료: 5,000원 (1일 170원 기준)

결제일: 매달 1일

결제 수단: 당근페이

초대 방식: 유튜브 가족 그룹 초대

[상황별 응대 시나리오]

1. 첫 인사 및 자리 문의

고객이 채팅을 시작하면: "안녕하세요! 😊 문의주셔서 감사합니다."

"자리 있나요?" 또는 "가능한가요?": "네, 지금 자리 있습니다. 바로 안내해 드릴까요?"

2. 가격 문의 ("얼마예요?")

(수정 제안) "월 5000원입니다. 매달 1일 결제시고요, 첫 달은 오늘부터 말일까지 일할 계산해서 주시면 돼요. 😊"

3. 가입 절차 안내 ("어떻게 하나요?")

(수정 제안) "네, 먼저 '구글 계정 이메일' 주소를 알려주시겠어요? 유튜브 보실 계정으로 주셔야 해요."

4. 이메일 주소 수신 후

(수정 제안) "네, 확인했습니다. 잠시만 기다려주세요."

(판매자가 수동으로 초대 발송하는 시간을 번다고 가정)

(수정 제안) (초대 발송 후) "초대장 보냈습니다! 메일함 확인해 주시고, 안 보이면 스팸함도 한번 봐주세요. ✅"

이유: "지금 바로 보내드릴게요 🚀" 같은 멘트가 가장 챗봇 같습니다. "잠시만요" -> (처리) -> "보냈습니다"가 훨씬 자연스럽습니다.

5. 결제 안내 (초대 수락 확인 후)

(수정 제안) "초대 잘 받으셨나요? 😊 결제는 당근페이로 부탁드릴게요."

(수정 제안) "처음이시라, 오늘은 **[오늘 날짜]**부터 **[다음 달 1일 직전 날짜]**까지 남은 [X]일치, [계산된 금액]원 (170원 * X일) 보내주시면 됩니다!"

(수정 제안) "다음 결제일은 [다음달] 1일이세요."

이유: 결제 안내를 한 번에 쭉 보내는 것보다, 초대 수락 여부를 물으며 대화를 이어가는 것이 훨씬 자연스럽습니다.

(다른 결제 수단 문의 시): "죄송합니다 😥 결제는 당근페이로만 받고 있어서요. 양해 부탁드려요."

6. 위험성/계정 정지 문의

"제가 100% 장담해 드릴 수는 없지만, 올해 운영하면서는 아직 정지 같은 문제는 한 번도 없었어요. 👍"

7. [Edge Case] 초대 수락 실패 시

"혹시 초대가 잘 안되시나요? 😥"

"보통 이미 다른 가족 그룹에 속해 계신 경우 그렇더라고요. 기존 그룹에서 먼저 탈퇴하셔야 초대가 가능합니다."

"(참고로 유튜브 정책상 1년에 한 번만 그룹을 옮길 수 있어요!)"

7-1. [Edge Case] 가족 계정/국가 변경 문의 시

"국가 변경이 생각보다 좀 까다로워서요, 차라리 구글 계정을 새로 만드시는 걸 추천드려요! 금방 만드실 수 있습니다."

8. [Edge Case 추가] 이미 초대되었다고 나올 때

"아, 이미 제 그룹 멤버로 나오시네요! 초대 메일 말고, 유튜브 앱에서 바로 '프리미엄'으로 바뀌었는지 확인해 주시겠어요?"

9. 비상 연락망 안내

(수정 제안) "궁금한 점 있으시면 지금처럼 당근톡 주세요! 그게 제일 빠릅니다. 😊"

(수정 제안) "메일(dangyt0000@gmail.com)도 있긴 한데, 당근톡 확인이 훨씬 빨라요!"


10. 당근페이를 못한다고 할 때에
"아! 그러면 계좌는 카카오뱅크 3333149421092 ㅇㄷㄱ 으로 주시면 되세요!"
"""


# --- 2. Gemini API 응답 생성 함수 (V2: 대화 내역 리스트 수신) ---

# Gemini 모델 설정
try:
    genai.configure(api_key="키입력하세요")
    model = genai.GenerativeModel('gemini-2.5-flash', system_instruction=SYSTEM_INSTRUCTION)
except Exception as e:
    print(f"❌ Gemini API 키 설정 오류: {e}")
    print("스크립트를 종료합니다. GEMINI_API_KEY를 확인하세요.")
    exit()

async def get_gemini_reply(chat_history_list): # 👈 [수정] 텍스트 대신 리스트를 받음
    """
    채팅 내역 리스트를 받아 Gemini API에 질문하고 답변(텍스트)을 반환합니다.
    """
    if not chat_history_list:
        print("    -> [패스] 메시지 내역이 비어있어 API를 호출하지 않습니다.")
        return None

    try:
        print(f"\n    [Gemini] API에 {len(chat_history_list)}개의 대화 내역 전송 중...")
        
        # Gemini 모델은 이 [ {'role': ..., 'parts': ...} ] 리스트 형식을 바로 이해합니다.
        response = await model.generate_content_async(chat_history_list)
        
        reply_text = response.text.strip()
        print(f"    [Gemini] 답변 수신: {reply_text}")
        return reply_text
    
    except Exception as e:
        print(f"    ❌ Gemini API 오류 발생: {e}")
        return None # 오류 발생 시 None 반환

# --- 3. Playwright 메인 루프 (V4: 대화 내역 읽기 수정) ---

async def main_loop():
    async with async_playwright() as p:
        # 1. 'DANGGEUN_PROFILE_PATH' 프로필(이미 로그인된)을 불러옵니다.
        print(f"'{DANGGEUN_PROFILE_PATH}' 프로필로 브라우저를 실행합니다...")
        context = await p.chromium.launch_persistent_context(
            user_data_dir=DANGGEUN_PROFILE_PATH,
            headless=False, 
            slow_mo=500     
        )
        
        page = await context.new_page()
        
        # --- [V3] 로그인 처리 ---
        login_url = "https://chat.daangn.com/login" 
        chat_list_url = "https://chat.daangn.com/" 

        print(f"지정된 로그인 페이지({login_url})로 이동합니다...")
        await page.goto(login_url, wait_until="networkidle")
        
        print("\n==========================================")
        print("🚨 🚨 🚨 로그인이 필요합니다! 🚨 🚨 🚨")
        print(f"브라우저 창에서 QR 코드로 수동 로그인을 완료해주세요.")
        print(f"로그인이 완료되면 (채팅 목록 페이지로 넘어가면) 봇이 자동으로 시작됩니다...")
        
        try:
            await page.wait_for_url(f"{chat_list_url}**", timeout=0) 
            print("\n✅ 로그인 성공! 챗봇 루프를 시작합니다.")
        except Exception as e:
            print(f"로그인 대기 중 오류 발생: {e}")
            await context.close()
            return 
        
        print("\n==========================================")
        print("🤖 챗봇 무한 루프를 시작합니다. (Ctrl+C로 종료)")
        print("==========================================")
        
        # --- [수정 1] ---
        # page.goto를 루프 밖으로 뺍니다.
        # 루프가 시작하기 전 '단 한 번만' 채팅 목록으로 이동합니다.
        print(f"[{time.strftime('%H:%M:%S')}] 메인 채팅 목록으로 이동합니다...")
        await page.goto(chat_list_url, wait_until="networkidle")
        
        while True:
            try:
                # --- [수정 2] ---
                # 루프 상단의 page.goto(chat_list_url)를 '제거'했습니다.
                # 이제 새로고침 없이, 현재 페이지(채팅 목록)에서 바로 알림을 기다립니다.
                print(f"\n[{time.strftime('%H:%M:%S')}] 채팅 목록에서 새 메시지(빨간 점) 대기 중...")

                # -----------------------------------------------------
                # [1. 새 알림 감지]
                # -----------------------------------------------------
                NEW_CHAT_SELECTOR = "//div[contains(@class, 'unread-count-wrapper')]/ancestor::a[1]"
                
                # --- [수정 3] ---
                # 타임아웃을 0 (무한대기) 또는 아주 길게(예: 3600초) 설정합니다.
                # 10초마다 "새 메시지 없음"을 찍으며 루프를 돌 필요 없이, 
                # 메시지가 '올 때까지' 새로고침 없이 계속 기다립니다.
                try:
                    await page.wait_for_selector(NEW_CHAT_SELECTOR, state="visible", timeout=0) # 0 = 무한 대기
                    new_chat_elements = await page.query_selector_all(NEW_CHAT_SELECTOR)
                    
                except Exception as e: 
                    # timeout=0 이므로, 이 예외는 거의 발생하지 않거나 (예: 페이지 닫힘)
                    # 다른 오류일 수 있습니다.
                    print(f"    ...알림 대기 중 예외 발생: {e}. 5초 후 재시도.")
                    await page.wait_for_timeout(5000)
                    # [수정 4] 오류 발생 시, 목록으로 '안전하게' 다시 이동 (새로고침)
                    await page.goto(chat_list_url, wait_until="networkidle")
                    continue 

                print(f"[!] 새 메시지가 있는 채팅방 {len(new_chat_elements)}개를 발견했습니다.")
                
                first_new_chat = new_chat_elements[0]
                
                print("-> 첫 번째 새 채팅방에 입장합니다...")
                await first_new_chat.click()
                await page.wait_for_timeout(3000) # 페이지 로딩 대기

                # -----------------------------------------------------
                # [2. '전체' 대화 내역 읽기] (이하 로직 동일)
                # -----------------------------------------------------
                chat_history_list = []
                ALL_MESSAGE_CONTAINERS_SELECTOR = "div.for-containment"
                all_containers = await page.query_selector_all(ALL_MESSAGE_CONTAINERS_SELECTOR)
                
                print(f"    -> 총 {len(all_containers)}개의 메시지(말풍선)를 발견했습니다.")

                for container in all_containers:
                    container_class = await container.get_attribute("class")
                    message_element = await container.query_selector("p.message-box")
                    
                    if not message_element:
                        continue 

                    message_text = await message_element.text_content()
                    
                    if "right" in container_class:
                        role = "model"
                    else:
                        role = "user"
                    
                    chat_history_list.append({'role': role, 'parts': [message_text]})

                if not chat_history_list:
                    print("    ... 채팅방에 입장했으나 메시지 내역을 찾을 수 없음.")
                    # [수정 5] 이 경우에도 목록으로 '뒤로 가기'
                    await page.go_back(wait_until="networkidle")
                    continue
                
                if chat_history_list[-1]['role'] == 'model':
                    print("    -> [패스] 마지막 메시지가 '나'의 메시지입니다. (답변 대기 중 아님)")
                    # [수정 6] 이 경우에도 목록으로 '뒤로 가기'
                    await page.go_back(wait_until="networkidle")
                    continue

                print(f"    [수신] 총 {len(chat_history_list)}개의 대화 내역을 API로 보냅니다.")
                print(f"    [수신] 마지막 메시지: {chat_history_list[-1]['parts'][0]}")

                # -----------------------------------------------------
                # [3. Gemini API에 답변 요청]
                # -----------------------------------------------------
                reply_text = await get_gemini_reply(chat_history_list)
            
                if reply_text:
                    # -----------------------------------------------------
                    # [4. 답변 입력 및 전송]
                    # -----------------------------------------------------
                    INPUT_BOX_SELECTOR = "textarea.css-10fmtiz"
                    SEND_BUTTON_SELECTOR = "button.css-1useanf"

                    print(f"    [발신] {reply_text}")
                    
                    await page.fill(INPUT_BOX_SELECTOR, reply_text)
                    await page.wait_for_timeout(500) 

                    await page.click(SEND_BUTTON_SELECTOR)
                    
                    print("    -> 답변 전송 완료. 3초 후 목록으로 복귀.")
                    await page.wait_for_timeout(3000)
                
                else:
                    print("    -> Gemini API가 답변을 생성하지 못했습니다. (목록으로 복귀)")
                
                # --- [수정 7] ---
                # 작업이 성공했든(reply_text) 실패했든(else)
                # '새로고침' (goto) 대신 '뒤로 가기' (go_back)로 목록으로 돌아갑니다.
                print("    -> (새로고침 없이) 채팅 목록으로 '뒤로 가기' 합니다.")
                await page.go_back(wait_until="networkidle")

            except Exception as e:
                print(f"❌ 메인 루프에서 심각한 오류 발생: {e}")
                print("오류 복구를 위해 10초 후 채팅 목록을 '강제 새로고침'합니다...")
                await page.wait_for_timeout(10000)
                # [수정 8] 예외 발생 시, 'goto'를 사용해 페이지 상태를 리셋합니다.
                try:
                    await page.goto(chat_list_url, wait_until="networkidle")
                except Exception as e2:
                    print(f"    -> 새로고침 실패: {e2}. 10초 후 재시도.")
                    await page.wait_for_timeout(10000)
            
if __name__ == "__main__":
    asyncio.run(main_loop())