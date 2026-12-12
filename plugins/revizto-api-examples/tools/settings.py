"""Settings: the Revizto accounts the program may use, and the program's preferences.

A connected Revizto account is a region plus the Client ID and Client Secret of a custom app made in the Revizto Developer portal.
A custom app works on a single Revizto account, so each one is one account. (In the code and the API this is called a "connection".)
"""
from core import config, hierarchy
from core.revizto_api import AUTH, USER_EMAIL, region_ids, region_name, regions
from core.server import page, route

page("/settings", "settings")


def _public(c):
    d = c.public()
    d["signedIn"] = AUTH.signed_in(c.id)
    d["email"] = USER_EMAIL.get(c.id) if d["signedIn"] else None   # who is signed in: memory only, like the sign-in itself
    d["regionName"] = region_name(c.region)
    return d


@route("GET", "/api/regions")
def api_regions(req):
    return [{"id": r["id"], "name": r["name"]} for r in regions()]


@route("GET", "/api/connections")
def api_connections(req):
    return [_public(c) for c in config.load_connections()]


@route("POST", "/api/connections")
def api_connection_add(req):
    b = req.body
    return _public(config.add_connection(b.get("region"), b.get("client_id"), b.get("client_secret"), region_ids()))


@route("POST", "/api/connections/secret")
def api_connection_secret(req):
    c = config.update_secret(str(req.body.get("id", "")), req.body.get("client_secret"))
    AUTH.sign_out(c.id)   # the sign-in was made with the old secret
    return _public(c)


@route("POST", "/api/connections/delete")
def api_connection_delete(req):
    cid = str(req.body.get("id", ""))
    config.delete_connection(cid)
    AUTH.sign_out(cid)
    return {"ok": True}


@route("POST", "/api/connections/signin")
def api_connection_signin(req):
    return {"url": AUTH.start(config.get_connection(str(req.body.get("id", ""))))}


@route("POST", "/api/connections/signout")
def api_connection_signout(req):
    AUTH.sign_out(str(req.body.get("id", "")))
    return {"ok": True}


@route("POST", "/api/connections/test")
def api_connection_test(req):
    """Check a signed-in account: who is signed in, and which account(s) the custom app is authorized for."""
    return hierarchy.learn(config.get_connection(str(req.body.get("id", ""))))


def _settings_out(s):
    return {"port": s["port"], "openBrowser": s["open_browser"], "unit": s["unit"], "separator": s["separator"], "cameraHeight": s["camera_height"],
            "csvFolder": s["csv_folder"], "photoEpsg": s["photo_epsg"], "dataFolder": str(config.USER_DATA), "clientData": config.client_data_status()}


@route("GET", "/api/settings")
def api_settings(req):
    return _settings_out(config.load_settings())


@route("POST", "/api/settings")
def api_settings_save(req):
    s = config.save_settings(req.body.get("port"), req.body.get("openBrowser"), req.body.get("unit"), req.body.get("separator"),
                             req.body.get("cameraHeight"), req.body.get("csvFolder"), req.body.get("photoEpsg"))
    return _settings_out(s)


@route("GET", "/api/client-data")
def api_client_data(req):
    return config.client_data_status()


@route("POST", "/api/client-data")
def api_client_data_set(req):
    """Choose where accounts and project data are saved (standard / custom / none) and move what exists."""
    from tools import issue_creator_from_csv   # a row that is being sent must not be left without its record in the new location
    warnings = issue_creator_from_csv.run_if_idle(lambda: config.set_client_data(str(req.body.get("mode", "")), req.body.get("path", "")))
    out = config.client_data_status()
    out["warnings"] = warnings
    return out


@route("POST", "/api/client-data/forget")
def api_client_data_forget(req):
    """Delete every saved account and every other piece of saved client data, and sign everything out."""
    from tools import issue_creator_from_csv   # an import in progress must not lose its record of the row being sent

    def forget():
        try:
            for c in config.load_connections():
                AUTH.sign_out(c.id)
        except config.ConfigError:
            pass
        config.forget_client_data()

    issue_creator_from_csv.run_if_idle(forget)
    return config.client_data_status()
