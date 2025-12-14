# chat/__init__.py
from flask import Blueprint

# chat_bp 라는 Blueprint 객체 생성
chat_bp = Blueprint('chat', __name__)

# chat.views 파일에서 라우트를 가져와 Blueprint에 연결합니다.
from . import views