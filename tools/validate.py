#!/usr/bin/env python3
"""Check that the documentation, case IDs, counts and manifests agree."""
import ast
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "app-store-rejections")
CASES = os.path.join(SKILL, "references", "cases")
OUTCOMES = {"Rejected", "Upload refused", "Submission blocked", "After release", "Caught early"}
problems = []


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


def load_cases():
    cases = {}
    for name in sorted(os.listdir(CASES)):
        for block in re.split(r"(?m)^### ", read(CASES, name))[1:]:
            head = re.match(r"`([a-z0-9-]+)` \S", block)
            if not head:
                problems.append("%s: bad heading: %s" % (name, block.splitlines()[0]))
                continue
            case = head.group(1)
            if case in cases:
                problems.append("%s: duplicate case %s" % (name, case))
            outcome = re.search(r"\*\*Outcome:\*\* ([A-Za-z ]+?) *(?:·|$)", block, re.M)
            cases[case] = outcome.group(1) if outcome else ""
            if cases[case] not in OUTCOMES:
                problems.append("%s: %s has no valid outcome" % (name, case))
            for field in (r"\*\*When:\*\* 20\d\d-\d\d", r"- \*\*Seen:\*\*", r"- \*\*Cause:\*\*",
                          r"- \*\*(Fix|Recommended fix):\*\*", r"- \*\*Check:\*\*"):
                if not re.search(field, block):
                    problems.append("%s: %s is missing %s" % (name, case, field))
    return cases


def load_rules(cases):
    text, rules = read(SKILL, "references", "requirements.md"), set()
    for block in re.split(r"(?m)^### ", text)[1:]:
        head = re.match(r"`([a-z0-9-]+)` \S", block)
        if not head:
            problems.append("requirements.md: bad heading: %s" % block.splitlines()[0])
            continue
        rule = head.group(1)
        if rule in rules or rule in cases:
            problems.append("requirements.md: duplicate ID %s" % rule)
        rules.add(rule)
        for field in (r"\*\*Status:\*\* \S", r"\*\*Source:\*\* \[[^]]+\]\(https://developer\.apple\.com/",
                      r"- \*\*Rule:\*\*", r"- \*\*Check:\*\*"):
            if not re.search(field, block):
                problems.append("requirements.md: %s is missing %s" % (rule, field))
    for rule in re.findall(r"(?m)^\|.*\| `([a-z0-9-]+)` \|$", text):
        if rule not in rules:
            problems.append("requirements.md: the table names an unknown rule %s" % rule)
    checked = re.search(r"Compared with Apple's pages on (\d{4})-(\d\d)-(\d\d)", text)
    dates = [int(part) for part in checked.groups()] if checked else []
    if "CHECKED = datetime.date(%s)" % ", ".join(map(str, dates)) not in read(SKILL, "scripts", "preflight.py"):
        problems.append("requirements.md and preflight.py give different comparison dates")
    return rules


def script_ids(name):
    """Collect the IDs that a script can print: the `see` argument, `see` variables and LINE_CHECKS."""
    found = set()

    def strings(node):
        return {n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)}

    for node in ast.walk(ast.parse(read(SKILL, "scripts", name))):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "add" \
                and len(node.args) == 5 and not isinstance(node.args[4], ast.Name):
            found |= strings(node.args[4])
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id == "see" and isinstance(node.value, ast.IfExp):
                found |= strings(node.value.body) | strings(node.value.orelse)
            elif node.targets[0].id == "LINE_CHECKS":
                for row in node.value.elts:
                    found |= strings(row.elts[-1])
    return found


def check_references(known):
    checklist = re.findall(r"(?m)^- \[ \].*`([a-z0-9-]+)`$", read(SKILL, "references", "checklist.md"))
    for name in checklist:
        if name not in known:
            problems.append("checklist.md: unknown ID %s" % name)
    for script in ("preflight.py", "store_check.py"):
        ids = script_ids(script)
        if len(ids) < 10:
            problems.append("%s: found only %d IDs; this check may be broken" % (script, len(ids)))
        for name in sorted(ids - known):
            problems.append("%s: unknown ID %s" % (script, name))


def check_links():
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
        for name in files:
            if not name.endswith(".md"):
                continue
            text = re.sub(r"(?s)```.*?```", "", read(folder, name))
            for target in re.findall(r"\]\(([^)#\s]+)", text):
                if "://" not in target and not os.path.exists(os.path.join(folder, target)):
                    problems.append("%s: broken link %s" % (name, target))


def check_manifests():
    plugin = json.loads(read(ROOT, ".claude-plugin", "plugin.json"))
    market = json.loads(read(ROOT, ".claude-plugin", "marketplace.json"))
    front = re.match(r"(?s)---\n(.*?)\n---\n", read(SKILL, "SKILL.md"))
    if not front:
        problems.append("SKILL.md: no frontmatter")
        return
    name = re.search(r"(?m)^name: (.+)$", front.group(1))
    description = re.search(r"(?m)^description: (.+)$", front.group(1))
    if not name or name.group(1) != "app-store-rejections":
        problems.append("SKILL.md: name does not match its folder")
    if not description or len(description.group(1)) > 1024:
        problems.append("SKILL.md: description is missing or over 1024 characters")
    if plugin["name"] not in [p["name"] for p in market["plugins"]]:
        problems.append("marketplace.json does not list the plugin")
    if "## %s " % plugin["version"] not in read(ROOT, "CHANGELOG.md"):
        problems.append("CHANGELOG.md has no entry for %s" % plugin["version"])


def check_counts(cases, rules):
    readme = read(ROOT, "README.md")
    expected = {"total": len(cases), "rejected": sum(o == "Rejected" for o in cases.values()),
                "rules": len(rules)}
    for label, number in expected.items():
        shown = re.search(r"<!-- %s -->(\d+)<!-- /%s -->" % (label, label), readme)
        if not shown or int(shown.group(1)) != number:
            problems.append("README.md: %s should be %d" % (label, number))


def main():
    cases = load_cases()
    rules = load_rules(cases)
    check_references(rules | set(cases))
    check_links()
    check_manifests()
    check_counts(cases, rules)
    for problem in problems:
        print("FAIL %s" % problem)
    if not problems:
        print("OK %d cases, %d requirements, links, manifests and counts agree" % (len(cases), len(rules)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
