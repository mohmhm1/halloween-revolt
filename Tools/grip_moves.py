"""How the scythe is held and swung. Places are in the chest's own directions: forward, right, up, in cm from the middle of the shoulders.
G: where the right hand is. D: where the handle points, towards the blade. B: where the blade points from there. yaw: chest turned to its left. lean: chest bent forward.
own: how much of the chest's turn belongs to the move (the rest is the walk's). zr, zl: where on the handle each hand is, cm from its middle."""
def K(G, D, B, yaw=0, lean=0, own=1, zr=-22, zl=-60): return dict(G=G, D=D, B=B, yaw=yaw, lean=lean, own=own, zr=zr, zl=zl)
CARRY = K((28, 14, -26), (.12, .42, .90), (-.45, .85, -.3), own=0, zr=2, zl=-38)
HELD = K((22, 34, -30), (.05, .12, 1), (.5, -.8, 0), own=0, zr=-8, zl=None)      # like the reaper: one hand, the other free
def L(D): return (D[1], -D[0], 0)      # a blade that leads to his left
def R(D): return (-D[1], D[0], 0)      # and to his right
def cut(G, D, side, **k): return K(G, D, side(D), **k)
back, mid, through = (.25, .95, .12), (.72, .69, -.12), (.86, .5, .02)
MOVES = {
    # the game counts these two as landed .46 s after the key
    "one": [(0, CARRY), (.26, cut((30, 27, -18), back, L, yaw=-42)), (.36, cut((29, 27, -17), back, L, yaw=-50, lean=-3)), (.46, cut((44, 18, -30), mid, L, yaw=36, lean=12)), (.55, cut((42, 12, -24), through, L, yaw=72, lean=8)), (.67, cut((41, 12, -23), through, L, yaw=75, lean=6)), (.98, CARRY)],
    "two": [(0, CARRY), (.24, cut((42, 12, -22), through, R, yaw=70)), (.38, cut((41, 12, -20), through, R, yaw=76, lean=-3)), (.48, cut((44, 18, -30), mid, R, yaw=24, lean=12)), (.57, cut((32, 27, -20), back, R, yaw=-42, lean=4)), (.69, cut((31, 27, -19), back, R, yaw=-46, lean=4)), (1.0, CARRY)],
    "wheel": [(0, CARRY), (.09, cut((44, 18, -30), mid, R, yaw=-6, lean=8)), (.60, cut((44, 18, -26), mid, R, yaw=6, lean=8)), (.72, CARRY)],
    "rush": [(0, CARRY), (.07, cut((30, 27, -24), back, L, yaw=-46, lean=14)), (.18, cut((44, 18, -34), mid, L, yaw=30, lean=20)), (.32, cut((42, 12, -28), through, L, yaw=74, lean=16)), (.42, cut((41, 12, -26), through, L, yaw=76, lean=10)), (.60, CARRY)],
    "split": [(0, CARRY), (.22, K((34, 10, 22), (-.55, .1, .83), (.83, 0, .55), lean=-16, zr=-30, zl=-70)), (.29, K((40, 8, 14), (-.1, .06, 1), (1, 0, .1), lean=-4, zr=-36, zl=-74)), (.42, K((46, 7, -34), (.87, -.08, -.48), (-.48, 0, -.87), lean=36, zr=-40, zl=-76)), (.62, K((46, 7, -34), (.87, -.08, -.48), (-.48, 0, -.87), lean=34, zr=-40, zl=-76)), (.85, CARRY)],
    "fling_r": [(0, CARRY), (.12, cut((40, 12, -36), (.8, .42, -.42), R, yaw=66, lean=16)), (.24, cut((44, 18, -26), (.72, .69, .02), R, yaw=12, lean=6)), (.34, cut((32, 27, -8), (.3, .85, .45), R, yaw=-45, lean=-6)), (.44, cut((31, 27, -7), (.3, .85, .47), R, yaw=-48, lean=-6)), (.62, CARRY)],
    "fling_l": [(0, CARRY), (.12, cut((30, 27, -34), (.35, .85, -.4), L, yaw=-44, lean=14)), (.24, cut((44, 18, -26), (.72, .69, .02), L, yaw=36, lean=6)), (.34, cut((42, 12, -8), (.75, .45, .48), L, yaw=72, lean=-6)), (.44, cut((41, 12, -7), (.75, .45, .5), L, yaw=74, lean=-6)), (.62, CARRY)],
}
