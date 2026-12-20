from scripts.ci_plan import git, validate_docs
paths = set(f for f in git("diff","--name-only","origin/dev").splitlines() if f.endswith(".md"))
for name in sorted(paths):
    try:
        validate_docs([name], paths, sections=True)
    except Exception as e:
        print(name, str(e))
    else:
        print(name, "PASS")
