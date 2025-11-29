"""User model"""
from simple_project.utils.helpers import validate_email


class User:
    def __init__(self, name, email):
        self.name = name
        self.email = email

    def validate(self):
        return validate_email(self.email)
