// Restaura um backup .sql.gz do Paperclip no Postgres embutido.
// Uso: node scripts/restore.mjs <arquivo.sql.gz> [porta=54329]
// Pare o Paperclip antes (scripts/restore.sh faz isso).
import { existsSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { execSync } from "node:child_process";
import path from "node:path";
const [file, port = "54329"] = process.argv.slice(2);
if (!file) { console.error("uso: node restore.mjs <backup.sql.gz> [porta]"); process.exit(2); }
const root = process.env.PAPERCLIP_NODE_MODULES || execSync("npm root -g").toString().trim();
const candidates = [
  path.join(root, "@paperclipai", "db", "dist", "backup-lib.js"),
  path.join(root, "paperclipai", "node_modules", "@paperclipai", "db", "dist", "backup-lib.js"),
];
const lib = candidates.find(existsSync);
if (!lib) { console.error("backup-lib do Paperclip não encontrado em", candidates); process.exit(1); }
const { runDatabaseRestore } = await import(pathToFileURL(lib).href);
await runDatabaseRestore({
  connectionString: `postgres://paperclip:paperclip@127.0.0.1:${port}/paperclip`,
  backupFile: path.resolve(file),
});
console.log("Restaurado:", file);
