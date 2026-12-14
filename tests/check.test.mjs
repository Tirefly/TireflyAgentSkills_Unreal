import { test } from 'node:test';
import assert from 'node:assert/strict';
import { resolve } from 'node:path';
import { entry, links } from '../scripts/check.mjs';

test('valid bilingual entry and native YAML types', () => {
  const text = '---\nname: trial\ndescription: 中文 use when testing\nuser-invocable: false\n---\nbody';
  assert.equal(entry(text,'trial')['user-invocable'],false);
  for (const [from,to] of [
    ['name: trial','name: Trial'],['name: trial','name: trial\nname: trial'],
    ['中文 use when testing','English only'],['中文 use when testing','null'],
    ['false','"false"'],['body',''],['body','汉'.repeat(1500)],
    ['name: trial','name: trial\nmodel: pinned']
  ]) assert.throws(()=>entry(text.replace(from,to),'trial'));
  assert.throws(()=>entry(text,'another'));
});

test('local links resolve from the document and stay in the package', () => {
  const root=resolve('.'), file=resolve('scripts/check.mjs');
  for(const path of ['../README.md','../README.md#title','https://example.org','#same'])
    assert.deepEqual(links(root,file,'[ok]('+path+')'),[]);
  for(const path of ['not-here.md','/absolute.md','../../outside.md','C:/host/file.md'])
    assert.equal(links(root,file,'[bad]('+path+')').length,1);
  assert.deepEqual(links(root,file,'```text\n[example](missing)\n```\n`[example](missing)`'),[]);
});

test('directory junctions do not expose repository-level files', () => {
  const file = resolve('skills/sample/SKILL.md');
  assert.equal(links(resolve('.'),file,'[root](../../README.md)').length,1);
});
