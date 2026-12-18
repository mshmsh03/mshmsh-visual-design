"""The runner picks up every tests/checks/*.py: this file proves it does, and what it hands over."""


def run(ctx):
    names = {"root", "sd", "out", "step", "skip", "py", "load", "node", "chrome", "can_render"}
    have = set(vars(ctx))
    ctx.step("tests/checks/*.py are run, with the helpers they need", names <= have, f"missing: {sorted(names - have)}")
    ctx.step("the skill folder handed to the checks holds SKILL.md", (ctx.sd / "SKILL.md").exists())
