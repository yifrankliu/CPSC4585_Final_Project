'''
Brute-force inference where we keep track of every possible world
and every valid outcome given a certain event.
'''

from A0_syntax_tree import *
import itertools

# keep track of the built world
class World:
    def __init__(self, coins):
        self.coins = coins
        self.pos = 0
        self.weight = 1.0
        self.status = True # keeps track that given the observed, if the current world is valid/not
    def __repr__(self):
        return f"World({self.coins}, {self.pos}, {self.weight}, {self.status})"

# recursive call to count the number of flips dependent on node type/syntax tree
def count_flips(node):
    if isinstance(node, Flip):
        return 1

    if isinstance(node, Const):
        return 0

    if isinstance(node, Var):
        return 0

    if isinstance(node, Observe):
        return count_flips(node.evidence) + count_flips(node.body)

    if isinstance(node, Let):
        return count_flips(node.value) + count_flips(node.body)

    if isinstance(node, If):
        return count_flips(node.cond) + count_flips(node.branch1) + count_flips(node.branch2)

    if isinstance(node, Or):
        return count_flips(node.left) + count_flips(node.right)

    if isinstance(node, And):
        return count_flips(node.left) + count_flips(node.right)

    if isinstance(node, Not):
        return count_flips(node.child)

    return 0
 
def build(prog):
    n = count_flips(prog)

    favorable_result = 0
    valid_worlds = 0

    for coins in itertools.product([False, True], repeat=n):
        world = World(coins)
        result = run(prog, {}, world)
        if world.status == True:
            valid_worlds += world.weight
            if result == True:
                favorable_result += world.weight

    return favorable_result/valid_worlds

# function to step through prog data structure, always returning bool
# three types of bool returns: world.status update/var assignmenet/final return value
# when a let is encountered, we enter the var assignment case and assigns let.name
# the result of whatever it's assigned to. since the world is already determined by itertools
# we know exactly what's happening in this run since all worlds are brute-force enumerated.
# when we hit an observe node, we enter world.status determination. here we check whether
# the current world/run fits the observed evidence, if valid for observed evidence
# this is a valid world and we can consider it as one of our total worlds/add to the denominator
# finally, the result of the whole prog body is whether we can use the result as a valid
# event in the numerator.
def run(prog, env, world):
    if isinstance(prog, Const):
        return prog.val

    if isinstance(prog, Var):
        return env[prog.name]

    if isinstance(prog, If):
        cond = run(prog.cond, env, world)
        branch1 = run(prog.branch1, env, world)
        branch2 = run(prog.branch2, env, world)
        if cond:
            return branch1
        else:
            return branch2
    
    if isinstance(prog, Not):
        return not(run(prog.child, env, world))

    if isinstance(prog, And): # python short circuits returns, so we need to run both sides before returning
        left = run(prog.left, env, world)
        right = run(prog.right, env, world)
        return left and right
    
    if isinstance(prog, Or):
        left = run(prog.left, env, world)
        right = run(prog.right, env, world)
        return left or right

    if isinstance(prog, Observe):
        if run(prog.evidence, env, world) == False:
            world.status = False
        return run(prog.body, env, world)

    if isinstance(prog, Flip):
        curr_coin = world.coins[world.pos]
        if world.coins[world.pos] == True:
            world.weight *= prog.p
        else:
            world.weight *= (1-prog.p)
        world.pos += 1
        return curr_coin

    # important to pass in the current env when running on value
    # since the current value in the let depends on the current env's assignment of values
    # when we go one level deeper into the body, it is important to pass in a new
    # environment with the current assignments, this is so that when we pop back
    # up to higher level envs after finish evaluating body will remember the
    # previous environments without having the body modify the original environment assignments
    if isinstance(prog, Let):
        new_env = {**env} # remember current env first before evaluating value
        new_env[prog.name] = run(prog.value, env, world)
        return run(prog.body, new_env, world)



