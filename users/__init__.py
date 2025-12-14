# users/__init__.py
from flask import Blueprint

# user_bp 라는 Blueprint 객체 생성
user_bp = Blueprint('users', __name__) 

# users.views 파일에서 라우트를 가져와 Blueprint에 연결합니다.
from . import views