def internal:
  any(.spec.hostnames[]?; ascii_downcase | endswith(".internal")) or
  any(.spec.parentRefs[]?; .sectionName == "websecure-internal");

def protected:
  any(.filters[]?;
    .type == "ExtensionRef" and
    .extensionRef.group == "traefik.io" and
    .extensionRef.kind == "Middleware" and
    .extensionRef.name == "internal-allowlist");

def resource: "\(.metadata.namespace)/\(.metadata.name)";

[.[] | select(.kind == "Middleware" and .apiVersion == "traefik.io/v1alpha1"
  and .metadata.name == "internal-allowlist" and .spec == $allowlist
  and (.spec.ipAllowList.sourceRange | length > 0))
  | .metadata.namespace] as $protectedNamespaces |
[.[] | select(.kind == "Certificate" and .metadata.namespace == "ingress"
  and .spec.secretName == "internal-hosts-tls") | .spec.dnsNames[]] as $names |
.[] |
if .kind == "HTTPRoute" and internal then
  . as $route |
  (select($protectedNamespaces | index($route.metadata.namespace) == null)
    | "\(resource): include the shared internal-allowlist in this namespace"),
  (select((.spec.rules | length) == 0 or any(.spec.rules[]; protected | not))
    | "\(resource): add the internal-allowlist filter to every rule"),
  (.spec.hostnames[]? as $host | select($names | index($host) == null)
    | "\(resource): add \($host) to the internal-hosts certificate")
elif .apiVersion == "k8up.io/v1" and .kind == "Schedule" and .spec.backup != null
  and .spec.backup.podSecurityContext.runAsUser != 0 then
  "\(resource): set backup.podSecurityContext.runAsUser to 0"
else empty end
