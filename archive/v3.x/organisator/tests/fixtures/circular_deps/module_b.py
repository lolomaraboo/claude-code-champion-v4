"""Module B"""
from circular_deps.module_c import ClassC


class ClassB:
    def __init__(self):
        self.c = ClassC()

    def do_something(self):
        return "B"
