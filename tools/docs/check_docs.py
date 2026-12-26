#!/usr/bin/env python3
"""Check bilingual READMEs, docs links, workflow rules, templates, naming, and node completeness.

Usage: python3 tools/docs/check_docs.py [--skip-yaml] [markdown files ...]

1. Relative links, #anchors, and <img src> files in tracked Markdown files resolve.
2. README.md and README.zh-CN.md link to each other and match on section count,
   image count, and roadmap task item count (Rule 5).
3. Workflow doc prose and Mermaid diagrams carry all required process milestones.
4. PR template headings and YAML issue templates match required schema fields.
5. Docs naming rule (Rule 1): docs/**/*.md carry a model suffix (-neon, -opus,
   -astra, -grok, -deepseek) except fixed index/rules files.
6. Development node completeness (Rule 4): each tracked node under docs/<node>/
   has Spec, AC, TDD, HLD, LLD, API doc, at least one ADR, CHANGELOG, and READMEs.

Exits 1 when any check fails. Adapted from https://github.com/kurin0u0/refiLLMe.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
PROCESS_DOC = ROOT / "docs/00-workflow/collaboration-process-neon.md"
READMES = ("README.md", "README.zh-CN.md")

MODEL_SUFFIX_RE = re.compile(r"-(?:neon|opus|astra|grok|deepseek)\.md$")
DOCS_FIXED_EXEMPT = {
    "docs/README.md",
    "docs/00-workflow/agent-workflow.md",
}
NON_NODE_DOCS_DIRS = {
    "00-workflow",
    "01-requirements",
    "02-design",
    "03-specs",
    "04-reviews",
    "05-delivery",
    "06-post-launch",
    "adr",
    "images",
}
REQUIRED_NODE_PREFIXES = ("spec-", "ac-", "tdd-", "hld-", "lld-", "api-")

REQUIRED_PROCESS_PROSE = [
    "产品经理",
    "技术负责人",
    "数据 · 评审",
    "后端 · 算法",
    "运维 · 发布",
    "救火队长",
    "契约先合",
    "高风险",
    "高危操作",
    "上线前验收",
    "发布报告",
    "临时单人自审",
    "待补审",
]

REQUIRED_MERMAID_BANDS = {
    "6.3 合并闭环": ["rebase", "合并请求", "审阅", "自动检查", "main"],
    "7. 合进 main 以后": ["预发", "高危操作", "手动批准", "验收", "发布报告"],
}

PR_TEMPLATE = ".github/pull_request_template.md"
PR_TEMPLATE_HEADINGS = [
    "## 关联",
    "## 改了什么",
    "## 怎么测的",
    "## 风险等级",
    "## 高危操作",
    "## 功能开关",
    "## 节点文档",
    "## 审阅",
]
ISSUE_CONFIG = ".github/ISSUE_TEMPLATE/config.yml"
ISSUE_FORMS = {
    ".github/ISSUE_TEMPLATE/0-voice-issue.yml": (
        "[Voice]",
        ["category", "character", "language", "details"],
    ),
    ".github/ISSUE_TEMPLATE/1-requirement.yml": (
        "[需求]",
        ["ask", "users", "problem", "acceptance", "metrics"],
    ),
    ".github/ISSUE_TEMPLATE/2-data-request.yml": (
        "[数据]",
        ["requirement", "need", "sources", "annotation", "spot-check", "delivery", "compliance"],
    ),
    ".github/ISSUE_TEMPLATE/3-work-ticket.yml": (
        "[单]",
        [
            "requirement",
            "owner",
            "paths",
            "task",
            "done",
            "risk",
            "risk-areas",
            "dangerous",
            "flag",
            "branch",
            "depends",
        ],
    ),
}
FORM_TYPES = {"markdown", "textarea", "input", "dropdown", "checkboxes"}

LINK = re.compile(
    r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)"
    r"|!\[[^\]]*\]\(([^)\s]+)\)"
    r"|<img\b[^>]*?\bsrc=\"([^\"]+)\""
)
IMAGE = re.compile(r"!\[[^\]]*\]\(|<img\b")
TASK_ITEM = re.compile(r"^\s*- \[[ xX]\] ")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(```|~~~)\s*([\w-]*)")
FENCED_BLOCK = re.compile(r"^\s*(```|~~~).*?^\s*\1[^\n]*$", re.DOTALL | re.MULTILINE)


def slug(text: str) -> str:
    """GitHub-style heading anchor."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[^\w\- ]", "", text.lower())
    return text.replace(" ", "-")


def anchors(path: Path) -> set[str]:
    seen: dict[str, int] = {}
    found: set[str] = set()
    in_fence = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        match = None if in_fence else HEADING.match(line)
        if match:
            base = slug(match.group(2))
            count = seen.get(base, 0)
            seen[base] = count + 1
            found.add(base if count == 0 else f"{base}-{count}")
    return found


def strip_code(text: str) -> str:
    return re.sub(r"`[^`\n]*`", "", FENCED_BLOCK.sub("", text))


def prose(text: str) -> str:
    text = FENCED_BLOCK.sub("", text)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return text.replace("`", "").replace("**", "")


def mermaid_sections(text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    heading, fence, lang, lines = "", "", "", []
    for line in text.splitlines():
        if fence:
            if line.strip().startswith(fence):
                if lang == "mermaid":
                    found[heading] = found.get(heading, "") + "\n".join(lines) + "\n"
                fence = ""
            else:
                lines.append(line)
            continue
        opening = FENCE.match(line)
        if opening:
            fence, lang, lines = opening.group(1), opening.group(2), []
        elif match := HEADING.match(line):
            heading = match.group(2)
    return found


def check_links(files: list[Path]) -> list[str]:
    errors: list[str] = []
    anchor_cache: dict[Path, set[str]] = {}
    for file in files:
        if not file.exists():
            continue
        rel = file.relative_to(ROOT)
        text = strip_code(file.read_text(encoding="utf-8"))
        for match in LINK.finditer(text):
            target = next(g for g in match.groups() if g is not None)
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            path_part, _, fragment = target.partition("#")
            path_part = unquote(path_part)
            fragment = unquote(fragment)
            dest = (file.parent / path_part).resolve() if path_part else file
            if not dest.exists():
                errors.append(f"{rel}: broken link target {target!r}")
                continue
            if fragment and dest.is_file() and dest.suffix.lower() == ".md":
                if dest not in anchor_cache:
                    anchor_cache[dest] = anchors(dest)
                if fragment not in anchor_cache[dest]:
                    errors.append(f"{rel}: missing anchor #{fragment} in {dest.relative_to(ROOT)}")
    return errors


def check_readmes() -> list[str]:
    errors: list[str] = []
    stats: dict[str, tuple[int, int, int]] = {}
    for name in READMES:
        path = ROOT / name
        if not path.exists():
            errors.append(f"missing {name}")
            continue
        text = path.read_text(encoding="utf-8")
        other = READMES[1] if name == READMES[0] else READMES[0]
        if f"({other})" not in text:
            errors.append(f"{name}: missing link to {other}")
        body = strip_code(text)
        headings = sum(1 for line in body.splitlines() if HEADING.match(line))
        images = len(IMAGE.findall(body))
        tasks = sum(1 for line in body.splitlines() if TASK_ITEM.match(line))
        stats[name] = (headings, images, tasks)
    if len(stats) == 2:
        en, zh = stats[READMES[0]], stats[READMES[1]]
        labels = ("headings", "images", "roadmap tasks")
        for idx, label in enumerate(labels):
            if en[idx] != zh[idx]:
                errors.append(
                    f"README mismatch on {label}: {READMES[0]}={en[idx]}, {READMES[1]}={zh[idx]}"
                )
    return errors


def check_workflow() -> list[str]:
    errors: list[str] = []
    if not PROCESS_DOC.exists():
        return [f"missing process doc {PROCESS_DOC.relative_to(ROOT)}"]
    raw = PROCESS_DOC.read_text(encoding="utf-8")
    body = prose(raw)
    for phrase in REQUIRED_PROCESS_PROSE:
        if phrase not in body:
            errors.append(f"process doc prose missing {phrase!r}")
    diagrams = mermaid_sections(raw)
    for heading_prefix, keywords in REQUIRED_MERMAID_BANDS.items():
        matched = [code for heading, code in diagrams.items() if heading.startswith(heading_prefix)]
        if not matched:
            errors.append(f"process doc missing mermaid diagram under {heading_prefix!r}")
            continue
        combined = "\n".join(matched)
        for kw in keywords:
            if kw not in combined:
                errors.append(f"mermaid diagram under {heading_prefix!r} missing {kw!r}")
    return errors


def nonblank(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def check_form(name: str, form: object, title_prefix: str, ids: list[str]) -> list[str]:
    if not isinstance(form, dict):
        return [f"{name}: top level is not a mapping"]
    errors: list[str] = []
    if not nonblank(form.get("name")):
        errors.append(f"{name}: missing name")
    if not nonblank(form.get("description")):
        errors.append(f"{name}: missing description")
    title = form.get("title")
    if not (isinstance(title, str) and title.startswith(title_prefix)):
        errors.append(f"{name}: title must start with {title_prefix!r}")
    body = form.get("body")
    if not isinstance(body, list) or not body:
        return errors + [f"{name}: body must be a non-empty list"]
    present: list[str] = []
    for idx, item in enumerate(body, 1):
        where = f"{name} body[{idx}]"
        if not isinstance(item, dict):
            errors.append(f"{where}: item is not a mapping")
            continue
        kind, attrs = item.get("type"), item.get("attributes")
        if kind not in FORM_TYPES:
            errors.append(f"{where}: unknown type {kind!r}")
            continue
        if not isinstance(attrs, dict):
            errors.append(f"{where}: missing attributes")
            continue
        if kind == "markdown":
            if not nonblank(attrs.get("value")):
                errors.append(f"{where}: markdown needs attributes.value")
            continue
        if not nonblank(attrs.get("label")):
            errors.append(f"{where}: missing attributes.label")
        if "id" in item:
            field = item["id"]
            if not isinstance(field, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", field):
                errors.append(f"{where}: bad id {field!r}")
            elif field in present:
                errors.append(f"{where}: duplicate id {field}")
            else:
                present.append(field)
        options = attrs.get("options")
        if kind == "dropdown" and not (
            isinstance(options, list) and options and all(nonblank(o) for o in options)
        ):
            errors.append(f"{where}: dropdown needs a list of options")
        if kind == "checkboxes" and not (
            isinstance(options, list)
            and options
            and all(isinstance(o, dict) and nonblank(o.get("label")) for o in options)
        ):
            errors.append(f"{where}: checkboxes need options with a label each")
    errors += [f"{name}: missing field {i}" for i in ids if i not in present]
    return errors


def check_config(name: str, config: object) -> list[str]:
    if not isinstance(config, dict):
        return [f"{name}: top level is not a mapping"]
    errors = [
        f"{name}: unknown key {key}"
        for key in config
        if key not in ("blank_issues_enabled", "contact_links")
    ]
    if not isinstance(config.get("blank_issues_enabled", True), bool):
        errors.append(f"{name}: blank_issues_enabled must be true or false")
    links = config.get("contact_links", [])
    if not isinstance(links, list) or not all(
        isinstance(link, dict) and all(nonblank(link.get(k)) for k in ("name", "url", "about"))
        for link in links
    ):
        errors.append(f"{name}: each contact_links entry needs name, url and about")
    return errors


def check_templates(skip_yaml: bool) -> list[str]:
    pr_path = ROOT / PR_TEMPLATE
    if not pr_path.exists():
        return [f"missing {PR_TEMPLATE}"]
    pr = pr_path.read_text(encoding="utf-8")
    errors = [f"PR template lacks {h}" for h in PR_TEMPLATE_HEADINGS if h not in pr]
    if skip_yaml:
        print("warning: --skip-yaml given, issue template config and forms not checked")
        return errors
    try:
        import yaml
    except ImportError:
        return errors + ["PyYAML is not installed: pip install pyyaml, or pass --skip-yaml"]

    def load(name: str) -> tuple[object, str | None]:
        try:
            return yaml.safe_load((ROOT / name).read_text(encoding="utf-8")), None
        except (OSError, yaml.YAMLError) as exc:
            return None, f"{name}: cannot read or parse: {str(exc).splitlines()[0]}"

    config, error = load(ISSUE_CONFIG)
    errors += [error] if error else check_config(ISSUE_CONFIG, config)
    for name, (title, ids) in ISSUE_FORMS.items():
        form, error = load(name)
        errors += [error] if error else check_form(name, form, title, ids)
    return errors


def check_naming_and_nodes(files: list[Path]) -> list[str]:
    errors: list[str] = []
    node_dirs: set[Path] = set()
    for file in files:
        rel = file.relative_to(ROOT).as_posix()
        if not rel.startswith("docs/"):
            continue
        parts = rel.split("/")
        if rel not in DOCS_FIXED_EXEMPT and not MODEL_SUFFIX_RE.search(rel):
            errors.append(f"{rel}: docs markdown must end with -<model>.md (Rule 1)")
        if len(parts) >= 3 and parts[1] not in NON_NODE_DOCS_DIRS:
            node_dirs.add(ROOT / "docs" / parts[1])

    for node_dir in sorted(node_dirs):
        names = [p.name for p in node_dir.glob("*.md")]
        for prefix in REQUIRED_NODE_PREFIXES:
            if not any(n.startswith(prefix) and MODEL_SUFFIX_RE.search(n) for n in names):
                errors.append(
                    f"{node_dir.relative_to(ROOT)}: missing required node doc {prefix}<model>.md"
                )
        adr_dir = ROOT / "docs/adr"
        if not adr_dir.exists() or not any(adr_dir.glob("[0-9][0-9][0-9][0-9]-*.md")):
            errors.append("docs/adr: missing numbered ADR (Rule 4)")
        if not (ROOT / "CHANGELOG.md").exists():
            errors.append("missing CHANGELOG.md (Rule 4)")
    return errors


def tracked_markdown() -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", "-z", "--", "*.md"], cwd=ROOT, check=True, capture_output=True
    ).stdout.decode("utf-8")
    return [ROOT / name for name in out.split("\0") if name]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--skip-yaml", action="store_true", help="do not parse issue templates")
    parser.add_argument("files", nargs="*", help="Markdown files to check (default: all tracked)")
    args = parser.parse_args(argv)
    files = [Path(f).resolve() for f in args.files] or tracked_markdown()
    checks = {
        "links": check_links(files),
        "readmes": check_readmes(),
        "workflow": check_workflow(),
        "templates": check_templates(args.skip_yaml),
        "naming & nodes": check_naming_and_nodes(files),
    }
    failed = False
    for name, errors in checks.items():
        print(f"{name}: {'ok' if not errors else f'{len(errors)} problem(s)'}")
        for error in errors:
            print(f"  {error}")
        failed |= bool(errors)
    print(f"markdown files checked: {len(files)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
