import io

p = '_diag_bore_trace.py'
s = open(p, encoding='utf-8', newline='').read()

old = '''    print()
    # *** WHICH DRUM FAILS, AND BY HOW MUCH. ***'''

new = '''    print()
    # *** THE MECHANISM, DECIDED BY THE NUMBERS AND NOT BY A STORY.
    # *** *** THE SAG's LAW IS `R*(1 - cos(a1))` WITH `R =
    # *** (L_drum - L_bond)/sin(a1)`. *** SO THE SAG GROWS WITH THE
    # *** DRUM's LENGTH AND WITH THE TURN. *** *** AND HERE IS THE
    # *** QUESTION THAT DECIDES EVERYTHING: *** IS THE SAG THE CAUSE OF
    # *** THE FAILURE, OR IS IT A SYMPTOM? *** THE TEST IS DIRECT: ***
    # *** IF THE SAG WERE THE CAUSE, *** THEN THE FAILING DRUM's SLACK
    # *** WOULD IMPROVE AS THE SAG FELL. *** SO THE SLACK IS PLOTTED
    # *** AGAINST THE SAG, *** AND THE SIGN OF THE TREND IS THE
    # *** ANSWER. *** A CONSTANT IS A SMELL, AND A SIGNED TREND IS THE
    # *** MEASUREMENT. ***
    print("  THE SLACK AGAINST THE SAG, AT THE FAILING DRUM", flush=True)
    print()
    _pairs = []
    for r, w in worst_overall:
        if w["the_j"] >= r["the_n"] - 3:
            _pairs.append((w["the_sag"], w["the_slack"]))
    _pairs.sort()
    n_p = len(_pairs)
    if n_p >= 4:
        # *** THE SIGN OF THE TREND, BY THE ENDS. ***
        _a = _pairs[:max(1, n_p // 4)]
        _b = _pairs[-max(1, n_p // 4):]
        _sa = sum(x[0] for x in _a) / len(_a)
        _sb = sum(x[0] for x in _b) / len(_b)
        _ka = sum(x[1] for x in _a) / len(_a)
        _kb = sum(x[1] for x in _b) / len(_b)
        print("      the low-sag quarter: the sag %.3f mm, the slack "
              "%.3f mm" % (_sa, _ka), flush=True)
        print("      the high-sag quarter: the sag %.3f mm, the slack "
              "%.3f mm" % (_sb, _kb), flush=True)
        if _sb > _sa and _kb > _ka:
            print("      *** THE SLACK IMPROVES WITH THE SAG. ***", flush=True)
            print("      *** SO THE SAG IS NOT THE CAUSE -- IT IS A "
                  "SYMPTOM. ***", flush=True)
            print("      *** WHAT MOVES WITH THE SAG IS THE DRUM's LENGTH, "
                  "***", flush=True)
            print("      *** AND THE DRUM's LENGTH IS WHAT MAKES THE SAG. "
                  "***", flush=True)
        elif _sb > _sa and _kb < _ka:
            print("      *** THE SLACK FALLS WITH THE SAG. ***", flush=True)
            print("      *** SO THE SAG IS THE CAUSE, *** and the bore's "
                  "law is", flush=True)
            print("      *** sized for a core that does not curve. ***",
                  flush=True)
        else:
            print("      *** THE TREND IS NOT SIGNED -- *** so the sag "
                  "alone does", flush=True)
            print("      *** not explain the failure, *** and something "
                  "else is at", flush=True)
            print("      *** work. ***", flush=True)
    print()
    # *** WHICH DRUM FAILS, AND BY HOW MUCH. ***'''

assert old in s
s = s.replace(old, new)
open(p, 'w', encoding='utf-8', newline='').write(s)
print('the mechanism test is added')
