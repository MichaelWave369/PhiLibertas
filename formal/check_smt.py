"""Optional local solver runner: use only an existing, trusted libz3 installation."""
import argparse
import ctypes as c
from pathlib import Path


def run(library):
    z3 = c.CDLL(str(library.resolve(strict=True)))

    def function(name, args, returns):
        target = getattr(z3, name)
        target.argtypes = args
        target.restype = returns
        return target

    pointer = c.c_void_p
    version = function("Z3_get_version", [c.POINTER(c.c_uint)] * 4, None)
    components = [c.c_uint() for _ in range(4)]
    version(*(c.byref(part) for part in components))
    print("Z3", ".".join(str(part.value) for part in components), flush=True)

    cfg = function("Z3_mk_config", [], pointer)
    context = function("Z3_mk_context", [pointer], pointer)
    del_cfg = function("Z3_del_config", [pointer], None)
    del_context = function("Z3_del_context", [pointer], None)
    evaluate = function("Z3_eval_smtlib2_string", [pointer, c.c_char_p], c.c_char_p)
    checks = ("identity", "authorization", "revision", "dependency", "interaction")
    for name in checks:
        config = cfg()
        ctx = context(config)
        del_cfg(config)
        try:
            answer = evaluate(ctx, (Path(__file__).parent / (name + ".smt2")).read_bytes())
            verdicts = answer.decode("ascii").split()
        finally:
            del_context(ctx)
        print(name + ":", " ".join(verdicts), flush=True)
        if verdicts != ["sat", "unsat"]:
            raise SystemExit("Unexpected result: " + name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path, help="Absolute path to an existing trusted libz3")
    run(parser.parse_args().library)
