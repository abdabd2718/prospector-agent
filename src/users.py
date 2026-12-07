"""
Demo multi-user support for the Prospector web app.

Soft login: pick a user + shared PIN. Each user has their own interests.xlsx under
data/users/<id>/. The shared radar / scans / paper pool stay team-level.
"""
import hashlib
import hmac
import json
import os
import shutil

import prospector as P

COOKIE = "prospector_user"
DEFAULT_PIN = "demo"
SECRET = os.environ.get("PROSPECTOR_SESSION_SECRET", "dpa-prospector-demo")

# Fresh profiles for the judge demo (written by scripts/seed_demo_users.py).
PROFILES = {
    "ekta": {
        "name": "Ekta",
        "role": "Quants / PE / Risk",
        "interests": {
            "private equity": 3, "valuation": 3, "nav": 2, "portfolio": 2,
            "risk": 3, "volatility": 2, "credit": 2, "factor": 2,
            "backtest": 2, "overfitting": 2, "look-ahead": 2,
            "forecasting": 1, "time series": 1, "stress test": 2,
        },
        "exclude": ["blockchain", "cryptocurrency", "quantum", "nft"],
        "work": [
            {"name": "PE valuation", "group": "Risk & Valuation",
             "text": "Valuation of private equity funds and portfolio companies: fund performance metrics, "
                     "NAV, fair value and cash flows."},
            {"name": "Risk measurement", "group": "Risk & Valuation",
             "text": "Measuring market and credit risk, volatility, stress tests and capital requirements "
                     "for investment and lending books."},
            {"name": "Quant research", "group": "Quant Research",
             "text": "Backtesting trading and investment strategies and factor research while avoiding "
                     "overfitting and look-ahead bias."},
        ],
        "find_ai": ["private equity", "valuation", "risk", "portfolio", "factor"],
        "topic_group": {
            "private equity": "Risk & Valuation", "valuation": "Risk & Valuation", "nav": "Risk & Valuation",
            "portfolio": "Risk & Valuation", "risk": "Risk & Valuation", "volatility": "Risk & Valuation",
            "credit": "Risk & Valuation", "stress test": "Risk & Valuation",
            "factor": "Quant Research", "backtest": "Quant Research", "overfitting": "Quant Research",
            "look-ahead": "Quant Research", "forecasting": "Quant Research", "time series": "Quant Research",
        },
    },
    "abhiram": {
        "name": "Abhiram",
        "role": "LLM / Software / Code Optimization",
        "interests": {
            "large language model": 3, "llm": 3, "agent": 3, "code": 3,
            "software": 2, "optimization": 3, "refactor": 2, "retrieval": 2,
            "evaluation": 2, "structured output": 2, "hallucination": 2,
            "tool use": 2, "prompt": 1, "codegen": 2,
        },
        "exclude": ["blockchain", "cryptocurrency", "quantum", "nft"],
        "work": [
            {"name": "LLM agents", "group": "LLM & Agents",
             "text": "Building LLM agents that call tools, run multi-step workflows and check their own "
                     "work, on local open models."},
            {"name": "Code optimization", "group": "LLM & Agents",
             "text": "Using language models to refactor, optimize and review software, with clear tests "
                     "and measurable performance gains."},
            {"name": "Software tooling", "group": "LLM & Agents",
             "text": "Shipping internal developer tools and AI-assisted coding workflows that reduce "
                     "review time without inventing unsafe changes."},
        ],
        "find_ai": ["large language model", "llm", "agent", "code", "optimization", "codegen",
                    "structured output", "hallucination", "retrieval", "evaluation", "tool use", "prompt",
                    "refactor", "software"],
        "topic_group": {
            "large language model": "LLM & Agents", "llm": "LLM & Agents", "agent": "LLM & Agents",
            "code": "LLM & Agents", "software": "LLM & Agents", "optimization": "LLM & Agents",
            "refactor": "LLM & Agents", "codegen": "LLM & Agents", "tool use": "LLM & Agents",
            "prompt": "LLM & Agents", "structured output": "LLM & Agents", "evaluation": "LLM & Agents",
            "hallucination": "Data Quality & Trust", "retrieval": "Retrieval & Documents",
        },
    },
}


def users_path(home=None):
    return os.path.join(home or P.HERE, "users.json")


def user_dir(user_id, home=None):
    return os.path.join(home or P.HERE, "users", user_id)


def user_settings_path(user_id, home=None):
    return os.path.join(user_dir(user_id, home), "interests.xlsx")


def load_users(home=None):
    path = users_path(home)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        data = json.load(f)
    users = {u["id"]: u for u in data.get("users", []) if u.get("id")}
    return {"pin": str(data.get("pin") or DEFAULT_PIN), "users": users}


def auth_enabled(home=None):
    return load_users(home) is not None


def public_users(home=None):
    data = load_users(home)
    if not data:
        return []
    return [{"id": u["id"], "name": u["name"], "role": u.get("role", "")} for u in data["users"].values()]


def sign(user_id):
    sig = hmac.new(SECRET.encode(), user_id.encode(), hashlib.sha256).hexdigest()[:24]
    return f"{user_id}.{sig}"


def verify_token(token, home=None):
    data = load_users(home)
    if not data or not token or "." not in token:
        return None
    user_id, sig = token.rsplit(".", 1)
    expected = sign(user_id).rsplit(".", 1)[1]
    if not hmac.compare_digest(expected, sig):
        return None
    return data["users"].get(user_id)


def login(user_id, pin, home=None):
    data = load_users(home)
    if not data:
        raise ValueError("Multi-user login is not configured")
    user = data["users"].get(user_id)
    if not user:
        raise ValueError("Unknown user")
    if str(pin or "") != str(data["pin"]):
        raise ValueError("Wrong PIN")
    if not os.path.exists(user_settings_path(user_id, home)):
        raise ValueError(f"Settings for {user['name']} are missing. Run scripts/seed_demo_users.py")
    return user, sign(user_id)


def profile_config(user_id):
    """Build a write_settings() config for one demo profile."""
    prof = PROFILES[user_id]
    cfg = dict(P.DEFAULT_CONFIG)
    if os.path.exists(P.CONFIG):
        with open(P.CONFIG) as f:
            cfg.update(json.load(f))
    cfg["interests"] = dict(prof["interests"])
    cfg["exclude"] = list(prof["exclude"])
    cfg["work"] = [dict(w) for w in prof["work"]]
    cfg["task_rows"] = []
    cfg["vote_form"] = ""
    # write_settings marks AI-find from areas must_mention; force via rebuilt radar topic lists
    groups = {g: [] for g in cfg["radar_topics"]}
    find_ai = set(prof.get("find_ai") or [])
    topic_group = prof.get("topic_group") or {}
    for topic in cfg["interests"]:
        g = topic_group.get(topic)
        if g in groups:
            groups[g].append(topic)
    cfg["radar_topics"] = groups
    # Ensure write_settings AI column: it uses must_mention[-1] from areas. Rebuild that list from find_ai.
    areas = []
    for a in cfg.get("areas", []):
        a = dict(a)
        if len(a.get("must_mention", [])) >= 2:
            a["must_mention"] = a["must_mention"][:-1] + [sorted(find_ai)]
        areas.append(a)
    cfg["areas"] = areas
    return cfg


def seed_demo(home=None, pin=DEFAULT_PIN, archive_shared=True):
    """Create users.json + per-user interests.xlsx. Archive the old shared interests.xlsx if present."""
    home = home or P.HERE
    if archive_shared:
        shared = os.path.join(home, "interests.xlsx")
        if os.path.exists(shared):
            bak_dir = os.path.join(home, "settings_backups")
            os.makedirs(bak_dir, exist_ok=True)
            dest = os.path.join(bak_dir, "interests_shared_before_users.xlsx")
            shutil.copyfile(shared, dest)
    users = []
    for user_id, prof in PROFILES.items():
        folder = user_dir(user_id, home)
        os.makedirs(folder, exist_ok=True)
        path = user_settings_path(user_id, home)
        P.write_settings(profile_config(user_id), path)
        users.append({"id": user_id, "name": prof["name"], "role": prof["role"]})
        # Keep a lightweight team file for CLI monthly scans (union of both leans is not needed);
        # rewrite shared interests as Ekta's quant baseline so `prospector.py scan` still works.
        if user_id == "ekta":
            P.write_settings(profile_config(user_id), os.path.join(home, "interests.xlsx"))
    payload = {"pin": pin, "users": users, "note": "Demo soft-login. Shared PIN for all users."}
    with open(users_path(home), "w") as f:
        json.dump(payload, f, indent=2)
        f.write("\n")
    return payload
