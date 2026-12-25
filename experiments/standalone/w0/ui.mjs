// Compile the existing UI with a single lab-only transport change. No in-tree output.
import { build } from '../../../frontend/node_modules/vite/dist/node/index.js';
import { fileURLToPath } from 'node:url';
import { join, resolve } from 'node:path';
import { mkdirSync } from 'node:fs';
const root = fileURLToPath(new URL('../../../frontend/', import.meta.url));
const outDir = resolve(process.argv[2], 'desktop-ui');
mkdirSync(outDir, { recursive: false });
let changes = 0;
await build({
  root, build: { outDir, emptyOutDir: false },
  plugins: [{
    name: 'synthetic-media-header', enforce: 'pre',
    transform(code, id) {
      if (resolve(id) !== join(root, 'src/utils.js')) return;
      const start = code.indexOf('  const session =');
      const end = code.indexOf('\n}', start);
      if (start < 0 || end < 0 || !code.slice(start, end).includes('&session=')) throw Error('Review mediaUrl');
      changes++;
      return code.slice(0, start) + '  return `/media?path=${encodeURIComponent(path)}`;' + code.slice(end);
    }
  }]
});
if (changes !== 1) throw Error('Unexpected media helper count');
