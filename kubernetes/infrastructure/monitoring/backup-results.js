// k8up posts one JSON result per volume and per database dump. This keeps the
// last file error count and its time for Prometheus. A Pushgateway keeps only
// the last volume of a namespace, so it hides errors in the others.
const results = new Map();

const label = (text) =>
  text.replace(/\\/g, "\\\\").replace(/"/g, '\\"').replace(/\n/g, "\\n");

export async function handle(request) {
  const path = new URL(request.url).pathname;
  if (request.method === "GET" && path === "/metrics") {
    let errorLines = "# TYPE k8up_backup_file_errors gauge\n";
    let timeLines = "# TYPE k8up_backup_result_time_seconds gauge\n";
    for (const { namespace, folder, errors, time } of results.values()) {
      const labels = `{namespace="${label(namespace)}",folder="${label(folder)}"}`;
      errorLines += `k8up_backup_file_errors${labels} ${errors}\n`;
      timeLines += `k8up_backup_result_time_seconds${labels} ${time}\n`;
    }
    return new Response(errorLines + timeLines, {
      headers: { "Content-Type": "text/plain; version=0.0.4" },
    });
  }
  if (request.method !== "POST" || path !== "/")
    return new Response("not found", { status: 404 });

  const body = await request.json().catch(() => null);
  // k8up also posts snapshot lists. They have no result.
  if (body && !body.backup_metrics) return new Response("ignored");
  const namespace = body?.name;
  const { Folder: folder, errors } = body?.backup_metrics ?? {};
  if (
    typeof namespace !== "string" ||
    typeof folder !== "string" ||
    !Number.isInteger(errors) ||
    errors < 0
  )
    return new Response("invalid result", { status: 400 });

  const key = JSON.stringify([namespace, folder]);
  if (!results.has(key) && results.size >= 200)
    return new Response("too many volumes", { status: 507 });
  const time = Math.floor(Date.now() / 1000);
  results.set(key, { namespace, folder, errors, time });
  console.log(`${namespace} ${folder}: ${errors} file errors`);
  return new Response("ok");
}

if (import.meta.main)
  Bun.serve({ port: 8080, maxRequestBodySize: 4 * 1024 * 1024, fetch: handle });
