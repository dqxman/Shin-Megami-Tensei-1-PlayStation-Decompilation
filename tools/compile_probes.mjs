// Compile before comparison. No game files, addresses or original instructions enter this process.
import { createCompiler } from '../build/cc/package/dist/index.node.js';
import { assemble } from '../build/asm/package/dist/index.js';
import fs from 'node:fs';
const units = JSON.parse(fs.readFileSync(0,'utf8'));
const compiler = await createCompiler();
const result = [];
try {
  for (const [unit, sources] of Object.entries(units)) {
    for (const opt of [1,2,3]) {
      for (const [layout,gpSize] of [['extern',0],['extern',8],['common',8]]) {
        const c = await compiler.compileSource(sources[layout], {
          filename:unit+'.c', gpSize, rawFlags:['-O'+opt,'-g0']
        });
        if (!c.success) throw Error(unit+JSON.stringify(c.diagnostics));
        for (const aspsxVersion of ['2.77','2.81']) {
          const a = assemble(c.asm,{gpSize, aspsxVersion});
          if (!a.success) throw Error(unit+JSON.stringify(a.diagnostics));
          const section = a.object.sections.find(s=>s.name==='.text');
          if(!section || a.object.functions.some(f=>f.section!=='.text')) throw Error('Unexpected section');
          result.push({unit,opt,layout,gpSize,aspsxVersion,functions:a.object.functions,
                       words:Array.from(section.words),relocations:section.relocations,
                       dataSections:a.object.sections.filter(s=>['.rdata','.sdata'].includes(s.name))
                         .map(s=>({name:s.name,bytes:Array.from(s.bytes),relocations:s.relocations}))});
        }
      }
    }
  }
} finally {compiler.dispose();}
process.stdout.write(JSON.stringify(result));
