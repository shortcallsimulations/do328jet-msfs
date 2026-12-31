// bundle a bench (node) with the msfs-sdk resolved from source, as ts/build.mjs does
import { build } from '/opt/npm-tools/node_modules/esbuild/lib/main.js';
import path from 'path'; import fs from 'fs';
const SDK = path.resolve('../ext/msfs-avionics-mirror/src/sdk');
const sdk = { name: 'sdk', setup(b) {
  b.onResolve({ filter: /^@microsoft\/msfs-sdk$/ }, () => ({ path: path.join(SDK, 'index.ts'), sideEffects: false }));
} };
const [src, out] = process.argv.slice(2);
await build({ entryPoints: [src], bundle: true, platform: 'node', format: 'cjs', target: 'es2020', outfile: out, plugins: [sdk], logLevel: 'warning',
  jsxFactory: 'FSComponent.buildComponent', jsxFragment: 'FSComponent.Fragment' });
console.log('built', out, (fs.statSync(out).size / 1024).toFixed(0) + ' KB');
