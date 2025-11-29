"""User service"""
from simple_project.models.user import User


class UserService:
    def create_user(self, name, email):
        user = User(name, email)
        if user.validate():
            return user
        return None
