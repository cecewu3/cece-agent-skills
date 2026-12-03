#!/usr/bin/env node
// Build a self-contained page from the diagram specification and the bundled assets.
import { createHash } from 'node:crypto';
import { closeSync, constants, fstatSync, lstatSync, mkdirSync, openSync, readFileSync, readSync, writeFileSync } from 'node:fs';
import { dirname, extname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { themes, validateSpec } from './spec.mjs';

const assets = fileURLToPath(new URL('../assets/', import.meta.url));
const maxBytes = 512 * 1024;
const readAsset = name => readFileSync(join(assets, name), 'utf8').replace(/\r\n?/g, '\n');

function readSpec(path) {
  if (extname(path).toLowerCase() !== '.json' || !lstatSync(path).isFile()) throw new Error('Expected a regular .json file');
  const fd = openSync(path, constants.O_RDONLY | (constants.O_NOFOLLOW || 0) | (constants.O_NONBLOCK || 0));
  try {
    const info = fstatSync(fd);
    if (!info.isFile() || info.size > maxBytes) throw new Error('Expected a JSON file of at most 512 KiB');
    const bytes = Buffer.allocUnsafe(maxBytes + 1);
    let size = 0;
    while (size < bytes.length) {
      const n = readSync(fd, bytes, size, bytes.length - size, null);
      if (!n) break;
      size += n;
    }
    if (size > maxBytes) throw new Error('Expected a JSON file of at most 512 KiB');
    try {
      return JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes.subarray(0, size)));
    } catch {
      throw new Error('Expected valid UTF-8 JSON');
    }
  } finally {
    closeSync(fd);
  }
}

const entities = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
const escapeHTML = str => str.replace(/[&<>"']/g, c => entities[c]);

function plainTitle(title) {
  for (let i = 0; i < 32; i++) {
    const next = title.replace(/\{(?:bl|cy|gr|am|pu|rd|dim|b|w):([^{}]*)\}/g, '$1');
    if (next === title) break;
    title = next;
  }
  return title;
}

export function compileDiagram(specPath, themeOverride = undefined) {
  const spec = readSpec(specPath);
  validateSpec(spec);
  const theme = themeOverride ?? spec.theme ?? 'terminal';
  if (!themes.includes(theme)) throw new Error('Expected a theme from ' + themes.join(', '));

  const engine = readAsset('engine.js');
  // A shared standalone page carries a substantial portion of the MIT renderer.
  const license = readFileSync(new URL('../LICENSE', import.meta.url), 'utf8').trim();
  const css = '/*!\n' + license + '\n*/\n' + readAsset('style.css') +
    (theme === 'terminal' ? '' : '\n' + readAsset('themes/' + theme + '.css'));
  const template = readAsset('template.html');
  // Hash the exact inline element body, including its surrounding newlines.
  const hash = createHash('sha256').update('\n' + engine + '\n').digest('base64');
  const fields = {
    __LANG__: escapeHTML(spec.lang || 'zh-CN'),
    __THEME__: theme,
    __TITLE__: escapeHTML(spec.pageTitle || plainTitle(spec.title || '') || 'Architecture'),
    __CSS__: css,
    __CSP_HASH__: hash,
    __SPEC__: JSON.stringify(spec).replace(/</g, '\\u003c'),
    __ENGINE__: engine,
  };
  const html = template.replace(/__LANG__|__THEME__|__TITLE__|__CSS__|__CSP_HASH__|__SPEC__|__ENGINE__/g, key => fields[key]);
  return { spec, html, theme };
}

const isCLI = process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url;
if (isCLI) {
  const args = process.argv.slice(2);
  if (!(args.length === 2 || (args.length === 4 && args[2] === '--theme'))) {
    console.error('Usage: node build.mjs <spec.json> <new.html> [--theme name]');
    process.exitCode = 2;
  } else {
    try {
      if (!['.html', '.htm'].includes(extname(args[1]).toLowerCase())) throw new Error('Expected a new .html or .htm output');
      const { html, theme, spec } = compileDiagram(args[0], args[3]);
      mkdirSync(dirname(resolve(args[1])), { recursive: true });
      writeFileSync(args[1], html, { flag: 'wx', mode: 0o600 });
      console.log(`Built ${theme} HTML with ${spec.nodes.length} nodes and ${(spec.edges || []).length} edges.`);
    } catch (error) {
      console.error(error.code === 'EEXIST' ? 'Output already exists; choose a new path.' : error.message);
      process.exitCode = 1;
    }
  }
}
