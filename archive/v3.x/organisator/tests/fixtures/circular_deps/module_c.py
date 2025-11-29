"""Module C"""
from circular_deps.module_a import ClassA


class ClassC:
    def __init__(self):
        self.a = ClassA()

    def do_something(self):
        return "C"
