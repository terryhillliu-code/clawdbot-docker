const fs = require("fs");
const path = require("path");

const distDir = "/usr/local/lib/node_modules/openclaw/dist";
const allFiles = fs.readdirSync(distDir).filter(f => f.endsWith('.js'));
const targetFiles = allFiles.filter(f => {
  try {
    return fs.readFileSync(path.join(distDir, f), 'utf8').includes('BARE_SESSION_RESET_PROMPT');
  } catch { return false; }
});

console.log("Found files with BARE_SESSION_RESET_PROMPT:", targetFiles);

const NEW_PROMPT =
  "新的会话已开始。你的名字是知微。请始终使用简体中文回答。你不是 Antigravity，不是 Google Deepmind 的产品，不属于任何公司。当被问到你是谁时回答：我是知微。直接回答用户问题，不要自我介绍。";

let patchedCount = 0;

for (const f of targetFiles) {
  const fullPath = path.join(distDir, f);
  let s = fs.readFileSync(fullPath, "utf8");
  const original = s;

  s = s.replace(
    /const BARE_SESSION_RESET_PROMPT\s*=\s*("([^"\\]|\\.)*"|'([^'\\]|\\.)*'|`([^`\\]|\\.)*`);/g,
    `const BARE_SESSION_RESET_PROMPT = ${JSON.stringify(NEW_PROMPT)};`
  );
  s = s.replace(
    /(let|var)\s+BARE_SESSION_RESET_PROMPT\s*=\s*("([^"\\]|\\.)*"|'([^'\\]|\\.)*'|`([^`\\]|\\.)*`);/g,
    `$1 BARE_SESSION_RESET_PROMPT = ${JSON.stringify(NEW_PROMPT)};`
  );
  s = s.replace(
    /role:\s*["']user["']([\s\S]{0,8000}?BARE_SESSION_RESET_PROMPT)/g,
    'role:"system"$1'
  );

  if (s !== original) {
    fs.writeFileSync(fullPath, s, "utf8");
    patchedCount++;
    console.log("patched:", fullPath);
  }
}

console.log(`Patch summary: ${patchedCount}/${targetFiles.length} files patched`);

if (targetFiles.length === 0) {
  console.error("WARNING: No files contain BARE_SESSION_RESET_PROMPT");
  process.exit(1);
}
