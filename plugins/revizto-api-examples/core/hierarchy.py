"""Accounts, licenses and projects (read-only)."""
from concurrent.futures import ThreadPoolExecutor

from . import config
from .revizto_api import ApiError, AuthRequired, call, current_user_email

WORKERS = 4                 # parallel API calls


UNAUTHORIZED = (-20, -204)  # "access denied": this app is not authorized for the account, or the account has no API access


def app_authorized(conn, account):
    """True unless Revizto says this app cannot use the account. Any other failure (an outage, say) gives the account the benefit of the doubt."""
    try:
        call(conn, "GET", "/v5/accounts/%s/licenses" % account)
        return True
    except ApiError as e:
        return e.code not in UNAUTHORIZED


def list_accounts(conn):
    """The accounts this custom app is authorized for. /v5/user/accounts can list more than that, so each account is
    probed with a cheap call and the ones that answer 'access denied' are left out. Returns {"accounts": [...], "hidden": n}."""
    cand, hidden = [], 0
    for a in (call(conn, "GET", "/v5/user/accounts") or {}).get("entities", []):
        if not a.get("uuid") or (a.get("options") or {}).get("isApiAccessAllowed") is False:
            hidden += 1
            continue
        cand.append({"uuid": a["uuid"], "title": a.get("title") or "(account)"})
    if cand:
        with ThreadPoolExecutor(max_workers=min(WORKERS, len(cand))) as ex:
            ok = list(ex.map(lambda a: app_authorized(conn, a["uuid"]), cand))
    else:
        ok = []
    accounts = [a for a, good in zip(cand, ok) if good]
    return {"accounts": accounts, "hidden": hidden + len(cand) - len(accounts)}


def learn(conn):
    """Ask Revizto who is signed in and which account(s) the custom app is authorized for, and remember the account names.
    Returns {"email", "accounts": [names], "hidden"}."""
    email = current_user_email(conn)
    found = list_accounts(conn)
    names = [a["title"] for a in found["accounts"]]
    config.set_accounts(conn.id, names)
    return {"email": email, "accounts": names, "hidden": found["hidden"]}


def list_licenses(conn, account):
    out, page = [], 0
    while True:
        d = call(conn, "GET", "/v5/accounts/%s/licenses" % account, {"page": page} if page else None) or {}
        out += d.get("data", [])
        page += 1
        if page >= int(d.get("pages", 1) or 1):
            break
    return [{"uuid": l.get("uuid"), "title": l.get("name") or "(license)"} for l in out]


def license_projects(conn, account):
    """Every license of the account with its projects under it: [{uuid, title, projects: [...], error?}]. A license whose projects cannot be read is
    listed empty with an `error` instead of failing the whole list."""
    lics = list_licenses(conn, account)

    def one(lic):
        try:
            return dict(lic, projects=list_projects(conn, lic["uuid"]))
        except ApiError as e:
            if isinstance(e, AuthRequired):
                raise
            return dict(lic, projects=[], error=str(e))
    with ThreadPoolExecutor(max_workers=4) as ex:
        return list(ex.map(one, lics))


def list_projects(conn, license_uuid):
    out, page = [], 0
    while True:
        d = call(conn, "GET", "/v5/project/list/%s/paged" % license_uuid, {"page": page, "limit": 100, "sorting": "name+"}) or {}
        out += d.get("data", [])
        page += 1
        if page >= int(d.get("pages", 1) or 1):
            break
    return [{"uuid": p.get("uuid"), "id": p.get("id"), "title": (p.get("title") or "(project)") + (" (archived)" if p.get("archived") else "")} for p in out]
