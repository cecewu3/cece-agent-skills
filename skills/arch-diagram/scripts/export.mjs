#!/usr/bin/env node
// Usage: node scripts/export.mjs spec.json new.mmd [new.md ...]
import { copyFileSync, constants, lstatSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { extname, join, resolve } from 'node:path';
import { compileDiagram } from './build.mjs';

const colors = { blue: '#79a8ff', cyan: '#5ad1e6', green: '#6fdc8c', amber: '#e8b25d',
  purple: '#b48cff', red: '#ff7b72', orange: '#ff9e3d', text: '#c9d1d9', dim: '#7d8590', faint: '#3a4450' };
const short = { bl: 'blue', cy: 'cyan', gr: 'green', am: 'amber', pu: 'purple', rd: 'red', or: 'orange' };
function color(key) {
  const name = Object.hasOwn(short, key) ? short[key] : key;
  return Object.hasOwn(colors, name) ? colors[name] : colors.faint;
}

function plain(value) {
  let s = Array.isArray(value) ? value.map(plain).join('\n') : String(value ?? '');
  let old;
  do {
    old = s;
    s = s.replace(/\{(?:bl|cy|gr|am|pu|rd|dim|b|w):([^{}]*)\}/g, '$1');
  } while (s !== old);
  return s;
}

// Keep user text inside a quoted Mermaid label. Fixed <br/> separators are generated here.
// Angle brackets are rendered as text even when the target enables Mermaid's HTML labels.
function label(value) {
  return plain(value).replace(/[<>&#"`|{}\[\]%\\]/g, c => {
    if (c === '<') return '‹';
    if (c === '>') return '›';
    return `#${c.codePointAt(0)};`;
  })
    .replace(/\r\n?|\n/g, '<br/>');
}

function exportMermaid(spec) {
  const nodes = spec.nodes ?? [], groups = spec.groups ?? [], notes = spec.notes ?? [], edges = spec.edges ?? [];
  const owners = new Map(), points = new Map(), layers = new Map(), flows = new Map();
  for (const [i, node] of nodes.entries()) {
    const id = `n${i}`;
    owners.set(node.id, id);
    points.set(id, [node.x + node.w / 2, node.y + (node.h ?? 80) / 2]);
    for (const row of node.rows ?? []) if (row.id) owners.set(row.id, id);
  }
  for (const [i, group] of groups.entries()) if (group.id) owners.set(group.id, `g${i}`);
  for (const [i, note] of notes.entries()) if (note.id) owners.set(note.id, `a${i}`);
  for (const [i, layer] of (spec.layers ?? []).entries()) layers.set(layer.id, `layer${i}`);
  for (const flow of spec.flows ?? []) flows.set(flow.id, flow);
  const endpoint = ref => typeof ref === 'string' ? owners.get(ref.split(/[.@]/)[0]) : undefined;
  let dx = 0, dy = 0;
  for (const edge of edges) {
    const a = points.get(endpoint(edge.from)), b = points.get(endpoint(edge.to));
    if (a && b) { dx += Math.abs(a[0] - b[0]); dy += Math.abs(a[1] - b[1]); }
  }
  const direction = ['LR', 'RL', 'TB', 'TD', 'BT'].includes(spec.direction) ? spec.direction : dx > dy * 1.3 ? 'LR' : 'TB';
  const lines = [`flowchart ${direction}`];
  function nodeLine(node) {
    const parts = [node.title, node.sub, node.text];
    for (const row of node.rows ?? []) parts.push([row.name, row.desc].filter(Boolean).join(' · '));
    if (node.pipeline) parts.push(node.pipeline.map(s => String(s).replace(/^~/, '')).join(' → '));
    parts.push(...[].concat(node.lines || []));
    for (const item of node.items ?? []) parts.push([item.title, plain(item.lines)].filter(Boolean).join(' · '));
    parts.push(node.footer);
    return `${owners.get(node.id)}["${parts.filter(Boolean).map(label).join('<br/>') || label(node.id)}"]:::${layers.get(node.layer) ?? 'neutral'}`;
  }
  const placed = new Set();
  const fits = (n, g) => n.x >= g.x && n.y >= g.y &&
    n.x + n.w <= g.x + g.w && n.y + (n.h ?? 0) <= g.y + g.h;
  const noteLine = (note, index) => `a${index}["${label(note.text)}"]:::neutral`;
  for (const [i, g] of groups.entries()) {
    const members = nodes.filter(n => !placed.has(n) && fits(n, g));
    const annotations = [...notes.entries()].filter(([, n]) => !placed.has(n) && fits(n, g));
    if (!members.length && !annotations.length) {
      lines.push(`  g${i}["${label(g.label ?? g.id)}"]:::neutral`);
      continue;
    }
    lines.push(`  subgraph g${i}["${label(g.label)}"]`);
    for (const member of members) { lines.push(`    ${nodeLine(member)}`); placed.add(member); }
    for (const [index, note] of annotations) { lines.push(`    ${noteLine(note, index)}`); placed.add(note); }
    lines.push('  end', `  style g${i} fill:transparent,stroke:${color(g.color)},stroke-dasharray:${g.solid ? '0' : '5 4'}`);
  }
  for (const node of nodes) if (!placed.has(node)) lines.push(`  ${nodeLine(node)}`);
  for (const [i, note] of notes.entries()) if (!placed.has(note)) lines.push('  ' + noteLine(note, i));
  let drawn = 0, omitted = 0;
  for (const e of edges) {
    const a = endpoint(e.from), b = endpoint(e.to);
    if (!a || !b || a === b) { omitted++; continue; }
    const f = flows.get(e.flow) ?? {}, dash = e.dash ?? f.dash, arrow = e.arrow ?? f.arrow;
    const op = dash ? (arrow === 'both' ? '<-.->' : arrow === false ? '-.-' : '-.->') : (arrow === 'both' ? '<-->' : arrow === false ? '---' : '-->');
    lines.push(`  ${a} ${op}${e.label ? `|"${label(e.label)}"|` : ''} ${b}`,
      `  linkStyle ${drawn++} stroke:${color(e.color || f.color || 'dim')},stroke-width:1.5px`);
  }
  for (const layer of spec.layers ?? []) lines.push(`  classDef ${layers.get(layer.id)} fill:#0e141b,stroke:${color(layer.color)},color:#c9d1d9`);
  lines.push('  classDef neutral fill:#0e141b,stroke:#3a4450,color:#c9d1d9');
  return { body: lines.join('\n') + '\n', omitted };
}

function main() {
  const [specPath, ...outputs] = process.argv.slice(2);
  if (!specPath || extname(specPath).toLowerCase() !== '.json' || !outputs.length || outputs.length > 8)
    throw new Error('usage: node scripts/export.mjs spec.json new.mmd [new.md …] (up to eight outputs)');
  const unique = new Set();
  for (const file of outputs) {
    const path = resolve(file);
    if (!['.mmd', '.md'].includes(extname(file).toLowerCase())) throw new Error('Mermaid outputs must end in .mmd or .md; use render.py for PNG');
    if (unique.has(path) || lstatSync(path, { throwIfNoEntry: false })) throw new Error(`Output must be a new file: ${file}`);
    unique.add(path);
  }
  const { spec } = compileDiagram(specPath);
  const { body, omitted } = exportMermaid(spec);
  const temp = mkdtempSync(join(tmpdir(), 'arch-mermaid-'));
  try {
    const raw = join(temp, 'output.mmd'), md = join(temp, 'output.md');
    writeFileSync(raw, body, { mode: 0o600 });
    writeFileSync(md, '```mermaid\n' + body + '```\n', { mode: 0o600 });
    for (const file of outputs) {
      copyFileSync(extname(file).toLowerCase() === '.md' ? md : raw, file, constants.COPYFILE_EXCL);
      console.log(`Created ${file}`);
    }
  } finally { rmSync(temp, { recursive: true, force: true }); }
  if (omitted) console.log(`Omitted ${omitted} coordinate-only, unresolved, or same-owner edges from the Mermaid flowchart.`);
}

try { main(); } catch (error) { console.error(error.message); process.exitCode = 2; }
