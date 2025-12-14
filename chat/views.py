# chat/views.py
from flask import jsonify, request
from . import chat_bp # 정의한 Blueprint 임포트

@chat_bp.route('/', methods=['GET'])
def get_chat_history():
    """ GET /chat/ - 전체 채팅 기록 조회 """
    # 인증 확인 로직...
    return jsonify({"history": ["Hello", "How are you?"]})

@chat_bp.route('/send', methods=['POST'])
def send_message():
    """ POST /chat/send - 메시지 전송 """
    data = request.json
    message = data.get('message')
    # 메시지 전송 및 DB 저장 로직...
    return jsonify({"message": "Message sent successfully", "content": message}), 200

@chat_bp.route('/room/<int:room_id>', methods=['GET'])
def get_room_details(room_id):
    """ GET /chat/room/{room_id} - 특정 채팅방 정보 조회 """
    return jsonify({"room_id": room_id, "members": 5})