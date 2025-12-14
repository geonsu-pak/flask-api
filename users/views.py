# users/views.py

from flask import jsonify, request, escape # 👈 escape 임포트
from . import user_bp
from .models import User, db # 모델과 DB 인스턴스 임포트
from datetime import datetime, timedelta, timezone
import jwt
import os # SECRET_KEY 등 환경 변수 사용을 위해 임포트
import bcrypt

# 설정 값 (config.py에서 가져오거나, 임시로 여기서 정의)
SECRET_KEY = 'your_secret_key_here' # app.config['SECRET_KEY'] 대신 임시로 사용
ACCESS_TOKEN_DURATION = timedelta(minutes=30)
REFRESH_TOKEN_DURATION = timedelta(days=7)


def generate_jwt(user_id: int, duration: timedelta):
    """Access Token 또는 Refresh Token을 생성합니다."""
    # 만료 시간 (exp)은 UTC 기준
    expiration_time = datetime.now(timezone.utc) + duration
    
    claims = {
        'user_id': user_id,
        'exp': expiration_time, # 만료 시각
        'iat': datetime.now(timezone.utc), # 발급 시각
        'nbf': datetime.now(timezone.utc) # Not Before
    }
    
    # PyJWT를 사용하여 토큰 서명
    return jwt.encode(claims, SECRET_KEY, algorithm="HS256")

# Access Token 생성
def generate_access_token(user_id: int):
    return generate_jwt(user_id, ACCESS_TOKEN_DURATION)

# Refresh Token 생성 및 DB 저장
def generate_refresh_token_and_save(user: User):
    token_string = generate_jwt(user.id, REFRESH_TOKEN_DURATION)
    expires_at = datetime.now(timezone.utc) + REFRESH_TOKEN_DURATION
    
    # 모델 헬퍼 함수를 사용하여 DB에 저장하고 커밋
    user.set_refresh_token(token_string, expires_at)
    db.session.commit()
    
    return token_string

@user_bp.route('/', methods=['POST'])
def create_user():
    """ POST /users/ - 새 사용자 생성 (회원가입) """
    data = request.json

    # ⚠️ XSS 대책: 입력 데이터 무력화 (Sanitization)
    # DB에 저장하기 전, 사용자 입력에 대해 HTML 이스케이프 처리
    username = str(escape(data.get('username')))
    email = str(escape(data.get('email'))) 
    password = data.get('password') 

    if not username or not email or not password:
        return jsonify({"message": "Required fields missing"}), 400

    # 1. 사용자 존재 여부 확인 (생략)
    # 1.1. 사용자 이름(username) 중복 확인
    if User.query.filter_by(username=username).first():
        return jsonify({"message": "Username already exists."}), 409 # 409 Conflict

    # 1.2. 이메일(email) 중복 확인
    if User.query.filter_by(email=email).first():
        return jsonify({"message": "Email already registered."}), 409 # 409 Conflict
    
    # 2. 새 사용자 생성 및 비밀번호 설정
    new_user = User(username=username, email=email)
    new_user.set_password(password)
    
    # 3. DB 저장
    db.session.add(new_user)
    db.session.commit()

    # 응답 시에는 XSS 방어된 (escape 처리된) 사용자 이름을 사용
    return jsonify({"message": f"User {username} created successfully", "id": new_user.id}), 201

# users/views.py

@user_bp.route('/login', methods=['POST'])
def login_user():
    """ POST /users/login - 사용자 로그인 및 Access/Refresh Token 발급 """
    data = request.json
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({"message": "Username and password required"}), 400

    # 1. 사용자 조회 (SQLAlchemy)
    user = User.query.filter_by(username=username).first()

    if user is None:
        return jsonify({"message": "Invalid credentials"}), 401
    
    # 2. 비밀번호 검증 (werkzeug.security 사용)
    # Golang의 bcrypt.CompareHashAndPassword와 동일 역할
    if not user.check_password(password):
        return jsonify({"message": "Invalid credentials"}), 401

    # 3. Access Token 발급
    access_token = generate_access_token(user.id)

    # 4. Refresh Token 발급 및 DB 저장
    refresh_token = generate_refresh_token_and_save(user)

# 5. 최종 응답 객체 생성 (Access Token만 JSON 본문에 포함)
    response_data = {
        "message": "Login successful",
        "accessToken": access_token,
        # ⚠️ RefreshToken 필드는 응답 JSON에서 제거합니다.
    }
    
    # Flask의 응답 객체를 수동으로 생성 (쿠키를 설정하기 위함)
    response = make_response(jsonify(response_data), 200)

    # ⭐️ 6. Refresh Token을 HttpOnly, SameSite=Strict 쿠키로 설정 ⭐️
    # Refresh Token의 만료 시간을 계산합니다.
    expires_at = datetime.now(timezone.utc) + REFRESH_TOKEN_DURATION

    response.set_cookie(
        'refresh_token',                # 쿠키 이름
        refresh_token,                  # 쿠키 값 (토큰 문자열)
        httponly=True,                  # JavaScript 접근 불가 (XSS 방어)
        secure=True,                    # HTTPS 환경에서만 전송 (프로덕션 필수)
        samesite='Strict',              # 👈 CSRF 방어를 위한 핵심 속성
        expires=expires_at,             # 쿠키 만료 시점
        path='/users/refresh'           # 토큰 갱신 엔드포인트에서만 전송되도록 제한
    )
    
    return response


# users/views.py

@user_bp.route('/refresh', methods=['POST'])
def refresh_token():
    """ POST /users/refresh - Refresh Token을 이용한 토큰 갱신 """
    # ⭐️ 변경점: 요청 본문 대신 쿠키에서 Refresh Token을 가져옵니다. ⭐️
    refresh_token_string = request.cookies.get('refresh_token')

    if not refresh_token_string:
        return jsonify({"message": "Refresh token missing in cookie"}), 401
    
    try:
        # 1. Refresh Token 파싱 및 검증 (서명 및 만료 시간 자동 검증)
        payload = jwt.decode(refresh_token_string, SECRET_KEY, algorithms=["HS256"])
        user_id = payload.get('user_id')
    except jwt.ExpiredSignatureError:
        return jsonify({"message": "Expired refresh token"}), 401
    except jwt.InvalidTokenError:
        return jsonify({"message": "Invalid refresh token"}), 401

    # 2. 사용자 및 DB에 저장된 토큰 정보 조회
    user = User.query.get(user_id)
    
    if user is None:
        return jsonify({"message": "User not found"}), 401

    # 3. DB에 저장된 토큰과 요청된 토큰이 일치하는지 확인
    is_valid_db_token = (
        user.refresh_token is not None and 
        user.refresh_token == refresh_token_string
    )

    if not is_valid_db_token:
        # 토큰 불일치 (재사용 시도 또는 강제 로그아웃됨)
        return jsonify({"message": "Revoked or mismatched refresh token"}), 401

    # 4. 새 Access Token 발급
    new_access_token = generate_access_token(user_id)

    # 5. 새 Refresh Token 발급 및 DB 업데이트 (보안 강화)
    new_refresh_token = generate_refresh_token_and_save(user) # db.session.commit 포함

    # 6. 최종 응답 객체 생성 및 새 쿠키 설정 (토큰 롤링)
    response_data = {"accessToken": new_access_token}
    response = make_response(jsonify(response_data), 200)

    # ⭐️ 새 Refresh Token을 쿠키로 재설정 (토큰 롤링) ⭐️
    expires_at = datetime.now(timezone.utc) + REFRESH_TOKEN_DURATION
    
    response.set_cookie(
        'refresh_token', 
        new_refresh_token, 
        httponly=True, 
        secure=True, 
        samesite='Strict', # 👈 새 쿠키에도 SameSite 적용
        expires=expires_at,
        path='/users/refresh'
    )

    return response

def check_jwt_auth():
    """JWT 인증을 확인하고 사용자 ID를 반환하는 가상의 미들웨어 함수"""
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return None, jsonify({"message": "Authorization header missing or invalid"}), 401
    
    token = auth_header.split(' ')[1]
    
    try:
        # JWT 디코드 및 검증 (PyJWT 사용)
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return payload.get('user_id'), None, None
    except jwt.ExpiredSignatureError:
        return None, jsonify({"message": "Access token expired"}), 401
    except jwt.InvalidTokenError:
        return None, jsonify({"message": "Invalid access token"}), 401

def token_required(f):
    """보호된 라우트를 위한 데코레이터"""
    @wraps(f)
    def decorated(*args, **kwargs):
        user_id, error_response, status_code = check_jwt_auth()
        if error_response:
            return error_response, status_code
        
        # 라우트 핸들러에 user_id를 전달
        return f(user_id, *args, **kwargs)
    return decorated

# 예시: 특정 사용자 조회 라우트에 적용
@user_bp.route('/<int:id>', methods=['GET'])
@token_required # 👈 JWT 헤더 인증 적용
def get_user(auth_user_id, id):
    # auth_user_id: 토큰에서 추출된 인증된 사용자 ID
    # id: URL 경로에서 추출된 조회 대상 사용자 ID
    
    # 🚨 권한 검사: 토큰 소유자만 자신의 정보를 볼 수 있도록 제한
    if auth_user_id != id:
        return jsonify({"message": "Permission denied"}), 403
        
    # 사용자 조회 및 반환 로직...
    # ...
    return jsonify({"id": id, "username": f"user_{id}"})