from interpreter import *
from syntax_tree import *
from collections import deque
import igraph as ig
import plotly.graph_objects as go
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection


class Node():
    def __init__(self, name, lo, hi):
        self.name = name
        self.lo = lo
        self.hi = hi
    def low(self, name):
        return self.lo if name == self.name else self
    def high(self, name):
        return self.hi if name == self.name else self


ZERO = Node("ZERO", None, None)
ONE = Node("ONE", None, None)


def list_vars(program, curr):
    '''
    Returns a list of all the variables in the given program.
    Will likely need to be turned into a set
    :param program: The program
    :param curr: For recursive purposes. Call as empty list initially
    :return: A list of variable names
    '''
    if isinstance(program, Flip):
        return curr

    if isinstance(program, Const):
        return curr

    if isinstance(program, Var):
        return curr + [program.name]

    if isinstance(program, Observe):
        return list_vars(program.evidence, curr) + list_vars(program.body, curr)

    if isinstance(program, Let):
        return list_vars(program.value, curr) + list_vars(program.body, curr)

    if isinstance(program, If):
        return list_vars(program.cond, curr) + list_vars(program.branch1, curr) + list_vars(program.branch2, curr)

    if isinstance(program, Or):
        return list_vars(program.left, curr) + list_vars(program.right, curr)

    if isinstance(program, And):
        return list_vars(program.left, curr) + list_vars(program.right, curr)

    if isinstance(program, Not):
        return list_vars(program.child, curr)

    return list(set(curr))

class BDD():

    def __init__(self, program):
        # implement rule i.e. max 2 heads later?
        self.vars = list_vars(program, [])
        self.order = {v : i for i, v in enumerate(self.vars)}
        # experiment with different ordering sometime
        self.num_vars = len(self.vars)
        self.nodes = {}
        self.root = self.apply(program)


    def first(self, v1, v2):
        '''
        Takes in two variable names and returns the name of the first
        :param v1:
        :param v2:
        :return:
        '''

        if self.order[v1] < self.order[v2]:
            return v1
        return v2

    def make(self, name, lo, hi):
        if lo == hi:
            return lo
        if (name, lo, hi) in self.nodes:
            return self.nodes[(name, lo, hi)]
        n = Node(name, lo, hi)
        self.nodes[(name, lo, hi)] = n
        return self.nodes[(name, lo, hi)]

    def apply(self, prog):
        # apply of a program should return a node
        if isinstance(prog, Var):
            return self.make(prog.name, ZERO ,ONE)

        if isinstance(prog, If):
            c = self.apply(prog.cond)
            then = self.apply(prog.branch1)
            els = self.apply(prog.branch2)
            return self.apply(Or(And(c, then), And(Not(c), els)))

        if isinstance(prog, Not):
            n = self.apply(prog.child)
            if n == ZERO:
                return ONE
            if n == ONE:
                return ZERO
            return self.make(n.name, self.apply(Not(n.lo)), self.apply(Not(n.hi)))

        if isinstance(prog, And):
            l = self.apply(prog.left) # nodes
            r = self.apply(prog.right)
            if l == ZERO or r == ZERO:
                new =  ZERO
            elif l == ONE:
                new = r
            elif r == ONE:
                new = l
            else:
                x = self.first(l.name, r.name)
                lo = self.apply(And(l.low(x), r.low(x)))
                hi = self.apply(And(r.high(x), l.high(x)))
                new = self.make(x, lo, hi)
            return new

        if isinstance(prog, Or):
            l = self.apply(prog.left)  # nodes
            r = self.apply(prog.right)
            if l == ONE or r == ONE:
                new = ONE
            elif l == ZERO:
                new = r
            elif r == ZERO:
                new = l
            else:
                x = self.first(l.name, r.name)
                lo = self.apply(Or(l.low(x), r.low(x)))
                hi = self.apply(Or(r.high(x), l.high(x)))
                new = self.make(x, lo, hi)
            return new

        if isinstance(prog, Node):
            return prog

        else:
            raise NotImplementedError

    def print(self):
        # for each level, count how many in the level, center around 0 , -level
        # and plot.
        # level counts
        level_cts = []
        q = deque([self.root])
        while q:
            ct = len(q)
            level_cts.append(ct)
            for _ in range(ct):
                node = q.popleft()
                if node.lo:
                    if node.lo != ZERO and node.lo != ONE:
                        q.append(node.lo)
                if node.hi:
                    if node.hi != ZERO and node.hi != ONE:
                        q.append(node.hi)

        xs = [] # three parallel arrays for point data
        ys = []
        labels = []
        hi_edges = [] # containing pair of tuples [(x1, y1), (x2, y2)]
        lo_edges = []
        level_idx = [-(ct // 2) for ct in level_cts]

        max_depth = len(level_cts)
        # predraw the terminals
        xs.append(-1)
        xs.append(1)
        ys.append(-max_depth)
        ys.append(-max_depth)
        labels.append("ZERO")
        labels.append("ONE")


        def traverse(n, depth):

            y = self.order[n.name]
            x = level_idx[y]
            xs.append(x)
            ys.append(-y)
            labels.append(n.name)
            level_idx[y] += 1
            if n.lo is not None:
                if n.lo == ZERO:
                    lo_edges.append([(x, -y), (-1, -max_depth)])
                elif n.lo == ONE:
                    lo_edges.append([(x, -y), (1, -max_depth)])
                else:
                    ch_y = self.order[n.lo.name]
                    lo_edges.append([(x, -y), (level_idx[ch_y], -ch_y)])
                    traverse(n.lo, depth + 1)

            if n.hi is not None:
                if n.hi == ZERO:
                    hi_edges.append([(x, -y), (-1, -max_depth)])
                elif n.hi == ONE:
                    hi_edges.append([(x, -y), (1, -max_depth)])
                else:
                    ch_y = self.order[n.hi.name]
                    hi_edges.append([(x, -y), (level_idx[ch_y], -ch_y)])
                    traverse(n.hi, depth + 1)




        traverse(self.root, 0)
        fig, ax = plt.subplots()

        ax.plot(xs, ys, 'o')

        for i in range(len(xs)):
            ax.annotate('%s' %labels[i], xy=(xs[i] + 0.025, ys[i]+0.025))

        hilc = LineCollection(hi_edges, linewidths=2)
        lolc = LineCollection(lo_edges, linewidths=2, linestyle='dotted')

        ax.add_collection(hilc)
        ax.add_collection(lolc)
        return ax


test1 = And(Or(Var("a"), Var("b")), Var("c"))
# test1 = And(Var("a"), Var("b"))

test = BDD(test1)
ax = test.print()
plt.show()
