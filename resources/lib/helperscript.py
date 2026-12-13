import sys
import sqlite3
import urllib.parse
import xbmc
import xbmcaddon
import xbmcgui
import utils as sc

# Common config constants (avilable in all modules)
ADDON_NAME = "plugin.video.sc"
ADDON_SHORTNAME = "SC"
ADDON = xbmcaddon.Addon(id=ADDON_NAME)

def ctx_add_favourite(user, user_id=None):
    "Adds username to database. Remove first if already exists. user_id is optional."

    db_con = sc.connect_favourites_db()
    c = db_con.cursor()
    c.execute(sc.Q_DEL_FAVOURITE, (user,))
    db_con.commit()
    # If user_id not passed, try to resolve it via API (best-effort)
    if not user_id:
        try:
            model_id, err = sc.get_model_id_for_user(user)
            if model_id:
                user_id = model_id
        except Exception as e:
            xbmc.log(ADDON_NAME + f": Failed to lookup user_id for {user}: {e}", xbmc.LOGDEBUG)
    try:
        # explicit column names: works with old and new schema (user_id may be NULL)
        c.execute(sc.Q_ADD_FAVOURITE, (user, user_id))
        xbmc.log(ADDON_NAME + f": Added favourite {user} with user_id {user_id}", 1)
        db_con.commit()
    except sqlite3.IntegrityError:
        pass


def ctx_remove_favourite(user):
    "Removes username from database."

    db_con = sc.connect_favourites_db()
    c = db_con.cursor()
    try:
        c.execute(sc.Q_DEL_FAVOURITE, (user,))
        db_con.commit()
    except sqlite3.IntegrityError:
        pass

def ctx_online_favourite(action, model_id, user):
    "Adds or removes a favourite of the connected online account."
    import account
    L = sc.L
    heading = L(30801, "Online favourites")
    acc = account.load()
    if not acc:
        return
    if not model_id or model_id == "0":
        model_id, _ = sc.get_model_id_for_user(user)
    try:
        model_id = int(model_id)
    except (TypeError, ValueError):
        sc.notify(heading, L(30832, "The online favourite could not be changed."), True)
        return
    add = action == "add"
    ok = account.set_favourite(acc["session_id"], model_id, add)
    if ok is None:
        xbmcgui.Dialog().ok(heading, L(30815, "The online account session has expired. Please connect it again."))
        return
    if not ok:
        sc.notify(heading, L(30832, "The online favourite could not be changed."), True)
        return
    sc.notify(heading, (L(30830, "Added: {0}") if add else L(30831, "Removed: {0}")).format(user))
    # Refresh once the site lists the change, so labels and the online list are right
    account.wait_for_favourite(acc["session_id"], acc["user_id"], model_id, add)
    xbmc.executebuiltin("Container.Refresh")

def in_online_list():
    return "account=favourites" in xbmc.getInfoLabel("Container.FolderPath")

if sys.argv[2]:
    cmd = sys.argv[2]
    if cmd == "ctx_add_favourite":
        ctx_add_favourite(sys.argv[3])
        # The online list shows add or remove for the local favourites
        if in_online_list():
            xbmc.executebuiltin("Container.Refresh")
    if cmd == "ctx_online_favourite":
        ctx_online_favourite(sys.argv[3], sys.argv[4], sys.argv[5])
    if cmd == "ctx_remove_favourite":
        ctx_remove_favourite(sys.argv[3])
        xbmc.executebuiltin("Container.Refresh")
    if cmd == "account_connect":
        import account_server
        if account_server.connect_dialog():
            xbmc.executebuiltin("Container.Refresh")
    if cmd == "ctx_thumbnails_delete":
        sc.tool_thumbnails_delete_from_db()
        xbmc.executebuiltin("Container.Refresh")
    if cmd == "ctx_download_video":
        # Arguments are percent encoded by the caller, see get_ctx_for_video_item()
        if len(sys.argv) >= 7:
            sc.ctx_download_profile_video(
                urllib.parse.unquote(sys.argv[3]),   # model id
                urllib.parse.unquote(sys.argv[4]),   # username
                urllib.parse.unquote(sys.argv[5]),   # video id
                urllib.parse.unquote(sys.argv[6])    # "video" or "trailer"
            )
        else:
            xbmc.log(ADDON_NAME + ": ctx_download_video called with too few args: %s" % (sys.argv,), xbmc.LOGERROR)