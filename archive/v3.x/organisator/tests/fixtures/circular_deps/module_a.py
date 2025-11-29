"""Module A"""
from circular_deps.module_b import ClassB


class ClassA:
    def __init__(self):
        self.b = ClassB()

    def do_something(self):
        return "A"
