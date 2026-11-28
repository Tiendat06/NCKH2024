from flask import Blueprint
from app.middlewares.ChatMiddleWare import ChatMiddleware

chat = Blueprint('chat', __name__)

@chat.route('/chat', methods=['get'])
def index():
    return ChatMiddleware().index()