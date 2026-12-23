'''
Syntax Tree data structurue that to store programmes as trees
to be traversed.
'''
class Const:
    def __init__(self, inp_bool):
        self.val = inp_bool
    def __repr__(self):
        return f"Const({self.val})"
    def __eq__(self, other):
        return isinstance(other, Const) and self.val == other.val

class Var:
    def __init__(self, name):
        self.name = name
    def __repr__(self):
        return f"Var({self.name!r})"
    def __eq__(self, other):
        return isinstance(other, Var) and self.name == other.name

class Flip:
    def __init__(self, p):
        self.p = p
    def __repr__(self):
        return f"Flip(p={self.p})"
    def __eq__(self, other):
        return isinstance(other, Flip) and self.p == other.p

class Not:
    def __init__(self, arg):
        self.child = arg
    def __repr__(self):
        return f"Not({self.child})"
    def __eq__(self, other):
        return isinstance(other, Not) and self.child == other.child

class And:
    def __init__(self, left, right):
        self.left = left
        self.right = right
    def __repr__(self):
        return f"And({self.left}, {self.right})"
    def __eq__(self, other):
        return isinstance(other, And) and self.left == other.left and self.right == other.right

class Or:
    def __init__(self, left, right):
        self.left = left
        self.right = right
    def __repr__(self):
        return f"Or({self.left}, {self.right})"
    def __eq__(self, other):
        return isinstance(other, Or) and self.left == other.left and self.right == other.right

class If:
    def __init__(self, cond, branch1, branch2):
        self.cond = cond
        self.branch1 = branch1
        self.branch2 = branch2
    def __repr__(self):
        return f"If({self.cond}, {self.branch1},{self.branch2})"
    def __eq__(self, other):
        return isinstance(other, If) and self.cond == other.cond and self.branch1 == other.branch1 and self.branch2 == other.branch2

class Let:
    def __init__(self, name, value, body):
        self.name = name
        self.value = value
        self.body = body
    def __repr__(self):
        return f"Let({self.name!r}, {self.value}, {self.body})"
    def __eq__(self, other):
        return isinstance(other, Let) and self.val == other.val and self.body == other.body and self.env == other.env

class Observe:
    def __init__(self, evidence, body):
        self.evidence = evidence
        self.body = body
    def __repr__(self):
        return f"Observe({self.evidence}, {self.body})"
    def __eq__(self, other):
        return isinstance(other, Observe) and self.evidence == other.evidence and self.body == other.body

# only execute if this file is the main file we're running:
if __name__ == "__main__":
    test_programme = Let("a", Flip(0.3),
                     Let("b", Flip(0.8),
                         Observe(Or(Var("a"), Var("b")),
                                 Var("a"))))
    print(test_programme)

''' 
test_programme translates to:
a = flip(0.3)
b = flip(0.8)
observe a or b
return a
'''

