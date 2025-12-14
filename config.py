# config.py
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = 'your_secret_key_here'
    
    # ⭐️ SQLite DB 설정 추가 ⭐️
    # my_flask_app 폴더 안에 db.sqlite 파일을 생성합니다.
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'db.sqlite')
    SQLALCHEMY_TRACK_MODIFICATIONS = False # 불필요한 경고 및 오버헤드 방지