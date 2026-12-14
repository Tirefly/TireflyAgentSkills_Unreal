import { readFileSync, readdirSync, existsSync, realpathSync } from 'node:fs';
import { join, resolve, dirname, relative, isAbsolute, basename, sep } from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';

const require = createRequire(import.meta.url);
const dsh = join(process.env.APPDATA || '', 'npm/node_modules/@deepseek-ai/dsh/node_modules/yaml');
const yaml = require(existsSync(dsh) && isAbsolute(dsh) ? dsh : 'yaml');
const here = fileURLToPath(import.meta.url);
const base = dirname(dirname(here));
const limit = 4096;
const outside = p => p === '..' || p.startsWith('..' + sep) || isAbsolute(p);
const read = file => {
  const raw = readFileSync(file);
  const s = new TextDecoder('utf-8', {fatal:true, ignoreBOM:true}).decode(raw);
  if (s.startsWith('\uFEFF') || s.includes('\r')) throw Error('expected UTF-8 without BOM and LF');
  return s;
};

export function entry(text, name) {
  const match = /^---\n([\s\S]*?)\n---\n([\s\S]+)$/.exec(text);
  if (!match || !match[2].trim()) throw Error('invalid frontmatter or empty body');
  const meta = yaml.parse(match[1]);
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(name) || meta?.name !== name) throw Error('directory/name mismatch');
  if (typeof meta.description !== 'string' || !meta.description.trim()) throw Error('missing description');
  for (const key of ['agent','model','modelInvocable','userInvocable']) {
    if (Object.hasOwn(meta, key)) throw Error('unsupported binding: ' + key);
  }
  for (const key of ['disable-model-invocation','user-invocable']) {
    if (key in meta && typeof meta[key] !== 'boolean') throw Error('expected boolean: ' + key);
  }
  if (!/\p{Script=Han}/u.test(meta.description) || !/[A-Za-z]{3}/.test(meta.description))
    throw Error('description needs Chinese and English');
  if (Buffer.byteLength(text) > limit) throw Error('entry exceeds ' + limit + ' UTF-8 bytes');
  return meta;
}

export function links(root, file, text) {
  const errors = [];
  let fence;
  for (const [n,line] of text.split('\n').entries()) {
    const start = /^\s{0,3}(`{3,}|~{3,})/.exec(line)?.[1];
    if (start) {
      if (!fence) fence = start;
      else if (start.startsWith(fence)) fence = undefined;
      continue;
    }
    if (fence) continue;
    const plain = line.replace(/(`+).*?\1/g,'');
    for (const [,dest] of plain.matchAll(/\]\((?:<)?([^<>\s)#]+)/g)) {
      if (/^(?:https?:\/\/|mailto:)/i.test(dest)) continue;
      const path = decodeURIComponent(dest);
      const target = resolve(dirname(file),path);
      // A host may normalize ".." before resolving the installed directory junction.
      const fromSkill = relative(root,file).startsWith('skills' + sep);
      const toRoot = !relative(root,target).startsWith('skills' + sep);
      if (fromSkill && toRoot) {
        errors.push((n+1) + ' link escapes installed skills directory: ' + dest);
        continue;
      }
      if (/^(?:[\\/]|[a-z]:)/i.test(path) || outside(relative(root,target)) ||
          !existsSync(target) || outside(relative(realpathSync(root),realpathSync(target))))
        errors.push((n+1) + ' missing or external reference: ' + dest);
    }
  }
  return errors;
}

export function check(root) {
  const errors = [], names = new Set();
  const list = execFileSync('git',['--no-optional-locks','ls-files','-z','--cached','--others','--exclude-standard','--deduplicate'], {cwd:root,encoding:'utf8'}).split('\0').filter(Boolean);
  const tracked = new Set(list);
  for (const path of list) {
    const file = join(root,path);
    if (!existsSync(file)) { errors.push(path + ': missing'); continue; }
    if (!/\.(md|json|yaml|yml|mjs|py|ps1)$/i.test(path)) continue;
    try {
      if (outside(relative(realpathSync(root),realpathSync(file)))) throw Error('not a repository file');
      const text = read(file);
      if (path.endsWith('.json')) JSON.parse(text);
      if (/\.ya?ml$/i.test(path)) yaml.parse(text);
      if (path.endsWith('.md')) {
        for (const issue of links(root,file,text)) errors.push(path + ':' + issue);
        if (basename(file) === 'SKILL.md') {
          if (!/^skills\/[^/]+\/SKILL\.md$/.test(path)) throw Error('not installable');
          const name = basename(dirname(file));
          entry(text,name);
          names.add(name);
        }
      }
    } catch (error) { errors.push(path + ': ' + error.message.split('\n')[0]); }
  }
  const dirs = readdirSync(join(root,'skills'), {withFileTypes:true}).filter(d=>d.isDirectory());
  for (const d of dirs) {
    if (!tracked.has('skills/' + d.name + '/SKILL.md')) errors.push(d.name + ': missing entry');
  }
  if (!names.size) errors.push('no skills');
  console.log('Validated entries:',names.size);
  return errors;
}

if (process.argv[1] && realpathSync(process.argv[1]) === realpathSync(here)) {
  const errors = check(base);
  errors.forEach(s=>console.error(s));
  process.exitCode = errors.length ? 1 : 0;
}
