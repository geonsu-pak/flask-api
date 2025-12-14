# app.py (수정)
from flask import Flask
from config import Config
from flask_sqlalchemy import SQLAlchemy
from users import user_bp 
from chat import chat_bp 

# ⭐️ DB 인스턴스 전역 변수 생성 ⭐️
db = SQLAlchemy()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # ⭐️ DB 인스턴스 초기화 및 앱 연결 ⭐️
    db.init_app(app) 

    app.register_blueprint(user_bp, url_prefix='/users')
    app.register_blueprint(chat_bp, url_prefix='/chat')

    # 모든 모델이 정의된 후, 애플리케이션 컨텍스트 내에서 DB 테이블 생성
    with app.app_context():
        # users/models.py 파일이 임포트 되어 모델이 등록되어야 함
        import users.models 
        db.create_all() 

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)