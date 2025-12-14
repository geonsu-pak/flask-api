# users/models.py
from app import db # app.py에서 정의한 db 인스턴스 임포트
from sqlalchemy.sql import func
from werkzeug.security import generate_password_hash, check_password_hash
import datetime

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    hashed_password = db.Column(db.String(256), nullable=False)
    
    # ⭐️ Refresh Token 관련 필드 추가 (Golang 예제와 동일) ⭐️
    # 토큰 문자열 자체 (길이가 길 수 있으므로 String 사용)
    refresh_token = db.Column(db.String(512), nullable=True) 
    # 토큰 만료 시점 (UTC 시간 기준)
    refresh_token_expires_at = db.Column(db.DateTime, nullable=True) 
    
    created_at = db.Column(db.DateTime, server_default=func.now())
    updated_at = db.Column(db.DateTime, server_default=func.now(), onupdate=func.now())

    def set_password(self, password):
        """비밀번호를 해시하여 저장합니다."""
        self.hashed_password = generate_password_hash(password)

    def check_password(self, password):
        """저장된 해시와 비밀번호를 비교합니다."""
        return check_password_hash(self.hashed_password, password)
    
    # Refresh Token 관리 헬퍼 메서드
    def set_refresh_token(self, token_string, expires_at):
        """새 Refresh Token과 만료 시간을 DB에 저장합니다."""
        self.refresh_token = token_string
        self.refresh_token_expires_at = expires_at

    def __repr__(self):
        return f'<User {self.username}>'