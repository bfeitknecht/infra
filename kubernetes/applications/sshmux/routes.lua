-- Username routes of the sshmux (sshpiper Lua plugin). ssh sends no hostname,
-- so the username is the only thing to route by.
--   ssh -p 2222 0xbf.ch          any username  -> apex
--   ssh -p 2222 <name>@0xbf.ch   a name below  -> that app
-- After a change, raise 0xbf.ch/config-rev in sshpiper.yaml.

local apex = "apex-tui.apex.svc.cluster.local:2222"

local routes = {
  -- name = "<app>.<namespace>.svc.cluster.local:<port>",
}

-- The client logs in with the "none" method: no prompt, no key. Every app here
-- must be public and must accept "none" (sshpiper tries it first). The empty
-- password only satisfies the plugin: it requires an upstream credential.
function sshpiper_on_noauth(conn)
  return {
    host = routes[conn.sshpiper_user] or apex,
    username = conn.sshpiper_user,
    password = "",
  }
end
