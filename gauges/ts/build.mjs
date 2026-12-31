// DO328 instruments build (esbuild, msfs-sdk from the microsoft/msfs-avionics-mirror source; npm registry not reachable here)
import { build } from '/opt/npm-tools/node_modules/esbuild/lib/main.js';
import path from 'path'; import fs from 'fs';
import * as acorn from '/opt/npm-tools/node_modules/acorn/dist/acorn.mjs';
import * as walk from '/opt/npm-tools/node_modules/acorn-walk/dist/walk.mjs';
// v1.38: the sim's Coherent JS engine cannot parse a unary operator directly followed by await ('!await x', '-await x',
// 'typeof await x' -> SyntaxError, the instrument never registers, BaseInstrument.allInstrumentsLoaded stays false and EVERY gauge
// (systems host included) waits forever).  esbuild's minifier creates '!await' from 'const a = await f(); if (!a)'.  Wrap the operand.
function coherentFix(file) {
  let src = fs.readFileSync(file, 'utf8'); const ranges = [];
  walk.full(acorn.parse(src, { ecmaVersion: 2022, sourceType: 'script', preserveParens: true }), n => {
    if (n.type === 'UnaryExpression' && n.argument.type === 'AwaitExpression') ranges.push([n.argument.start, n.argument.end]);
  });
  if (!ranges.length) return 0;
  ranges.sort((a, b) => b[0] - a[0]);
  for (const [a, b] of ranges) src = src.slice(0, a) + '(' + src.slice(a, b) + ')' + src.slice(b);
  let left = 0; walk.full(acorn.parse(src, { ecmaVersion: 2022, sourceType: 'script', preserveParens: true }), n => {
    if (n.type === 'UnaryExpression' && n.argument.type === 'AwaitExpression') left++; });
  if (left) throw new Error(file + ': unary-await left after the fix: ' + left);
  fs.writeFileSync(file, src); return ranges.length;
}
const SDK = path.resolve('../ext/msfs-avionics-mirror/src/sdk');
const sdkNoSideEffects = { name: 'sdk', setup(b) {
  b.onResolve({ filter: /^@microsoft\/msfs-sdk$/ }, () => ({ path: path.join(SDK, 'index.ts'), sideEffects: false }));
  b.onResolve({ filter: /^\./ }, (a) => {
    if (!a.importer.startsWith(SDK)) return undefined;
    let p = path.resolve(path.dirname(a.importer), a.path);
    for (const ext of ['.ts', '.tsx', '/index.ts', '/index.tsx', '']) { if (fs.existsSync(p + ext) && fs.statSync(p + ext).isFile()) return { path: fs.realpathSync(p + ext), sideEffects: false }; }
    return undefined;
  });
} };
const entries = process.argv.slice(2);
for (const e of entries) {
  const [src, out] = e.split('=');
  const r = await build({ entryPoints: [src], bundle: true, format: 'iife', target: 'es2017', outfile: out, minify: !process.env.NOMIN,
    jsxFactory: 'FSComponent.buildComponent', jsxFragment: 'FSComponent.Fragment', plugins: [sdkNoSideEffects], logLevel: 'warning',
    legalComments: 'none', metafile: true });
  const nfix = coherentFix(out);
  console.log(out, (fs.statSync(out).size / 1024).toFixed(0) + ' KB' + (nfix ? '  (coherent: ' + nfix + ' unary-await wrapped)' : ''));
}
